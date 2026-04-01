"""Tool: run_cross_analysis - Join data across tables for complex queries."""

from database.models import get_connection


def query(
    analysis_type: str,
    date_from: str = None,
    date_to: str = None,
    filters: dict = None,
) -> dict:
    filters = filters or {}
    conn = get_connection()

    if analysis_type == "delayed_flights_complaints":
        return _delayed_flights_complaints(conn, date_from, date_to, filters)
    elif analysis_type == "weather_impact_analysis":
        return _weather_impact_analysis(conn, date_from, date_to, filters)
    elif analysis_type == "cancellation_complaint_correlation":
        return _cancellation_complaint_correlation(conn, date_from, date_to, filters)
    elif analysis_type == "crew_issue_impact":
        return _crew_issue_impact(conn, date_from, date_to, filters)
    elif analysis_type == "maintenance_delay_correlation":
        return _maintenance_delay_correlation(conn, date_from, date_to, filters)
    else:
        conn.close()
        return {"error": f"Unknown analysis type: {analysis_type}"}


def _build_date_filter(prefix: str, date_from: str, date_to: str) -> tuple:
    conditions = []
    params = []
    if date_from:
        conditions.append(f"DATE({prefix}) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append(f"DATE({prefix}) <= ?")
        params.append(date_to)
    return conditions, params


def _delayed_flights_complaints(conn, date_from, date_to, filters):
    """Analyze complaints for delayed flights."""
    date_conds, params = _build_date_filter("f.departure_time", date_from, date_to)
    min_delay = filters.get("min_delay_minutes", 0)
    date_conds.append("f.delay_minutes >= ?")
    params.append(min_delay)
    date_conds.append("f.status = 'delayed'")

    where = " AND ".join(date_conds)

    sql = f"""
        SELECT f.flight_number, f.origin, f.destination, f.delay_minutes, f.delay_reason,
               f.aircraft_type, f.departure_time,
               COUNT(pc.complaint_id) as complaint_count,
               GROUP_CONCAT(DISTINCT pc.category) as complaint_categories
        FROM flights f
        LEFT JOIN passenger_complaints pc ON f.flight_number = pc.flight_number
        WHERE {where}
        GROUP BY f.flight_number
        ORDER BY f.delay_minutes DESC
        LIMIT 50
    """
    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    results = [dict(zip(columns, row)) for row in rows]

    total_delayed = len(results)
    total_complaints = sum(r["complaint_count"] for r in results)
    avg_delay = round(sum(r["delay_minutes"] for r in results) / total_delayed, 1) if total_delayed else 0

    conn.close()
    return {
        "analysis": "delayed_flights_complaints",
        "results": results,
        "summary": {
            "total_delayed_flights": total_delayed,
            "total_complaints_on_delayed": total_complaints,
            "average_delay_minutes": avg_delay,
            "avg_complaints_per_delayed_flight": round(total_complaints / total_delayed, 2) if total_delayed else 0,
        },
    }


def _weather_impact_analysis(conn, date_from, date_to, filters):
    """Analyze weather impact on flights."""
    date_conds, params = _build_date_filter("w.report_date", date_from, date_to)
    airport = filters.get("airport_code")
    if airport:
        date_conds.append("w.airport_code = ?")
        params.append(airport)

    where = " AND ".join(date_conds) if date_conds else "1=1"

    sql = f"""
        SELECT w.airport_code, w.report_date, w.condition, w.is_disruptive,
               COUNT(CASE WHEN f.status = 'delayed' AND f.delay_reason = 'weather' THEN 1 END) as weather_delayed_flights,
               COUNT(CASE WHEN f.status = 'cancelled' THEN 1 END) as cancelled_flights,
               AVG(CASE WHEN f.delay_reason = 'weather' THEN f.delay_minutes END) as avg_weather_delay
        FROM weather_reports w
        LEFT JOIN flights f ON (f.origin = w.airport_code OR f.destination = w.airport_code)
            AND DATE(f.departure_time) = w.report_date
        WHERE {where}
        GROUP BY w.airport_code, w.report_date
        ORDER BY weather_delayed_flights DESC
        LIMIT 50
    """
    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    results = [dict(zip(columns, row)) for row in rows]

    disruptive_days = [r for r in results if r["is_disruptive"]]
    total_weather_delays = sum(r["weather_delayed_flights"] or 0 for r in results)

    conn.close()
    return {
        "analysis": "weather_impact_analysis",
        "results": results,
        "summary": {
            "total_days_analyzed": len(results),
            "disruptive_days": len(disruptive_days),
            "total_weather_delayed_flights": total_weather_delays,
        },
    }


def _cancellation_complaint_correlation(conn, date_from, date_to, filters):
    """Correlate cancellations with complaints and refunds."""
    date_conds, params = _build_date_filter("f.departure_time", date_from, date_to)
    date_conds.append("f.status = 'cancelled'")
    where = " AND ".join(date_conds)

    sql = f"""
        SELECT f.flight_number, f.origin, f.destination, f.departure_time,
               COUNT(DISTINCT pc.complaint_id) as complaint_count,
               COUNT(DISTINCT tc.ticket_id) as cancellation_count,
               SUM(tc.refund_amount) as total_refund,
               GROUP_CONCAT(DISTINCT pc.category) as complaint_categories
        FROM flights f
        LEFT JOIN passenger_complaints pc ON f.flight_number = pc.flight_number
        LEFT JOIN ticket_cancellations tc ON f.flight_number = tc.flight_number
        WHERE {where}
        GROUP BY f.flight_number
        ORDER BY complaint_count DESC
        LIMIT 50
    """
    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    results = [dict(zip(columns, row)) for row in rows]

    total_cancelled = len(results)
    total_complaints = sum(r["complaint_count"] for r in results)
    total_refunds = sum(r["total_refund"] or 0 for r in results)

    conn.close()
    return {
        "analysis": "cancellation_complaint_correlation",
        "results": results,
        "summary": {
            "total_cancelled_flights": total_cancelled,
            "total_complaints": total_complaints,
            "total_refund_amount_try": round(total_refunds, 2),
        },
    }


def _crew_issue_impact(conn, date_from, date_to, filters):
    """Analyze impact of crew issues on operations."""
    date_conds, params = _build_date_filter("f.departure_time", date_from, date_to)
    where = " AND ".join(date_conds) if date_conds else "1=1"

    sql = f"""
        SELECT f.flight_number, f.origin, f.destination, f.delay_minutes, f.status,
               f.departure_time,
               COUNT(DISTINCT ca.assignment_id) as total_crew,
               COUNT(DISTINCT CASE WHEN ca.status IN ('sick', 'replaced') THEN ca.assignment_id END) as crew_issues_count,
               COUNT(DISTINCT pc.complaint_id) as complaint_count
        FROM flights f
        LEFT JOIN crew_assignments ca ON f.flight_number = ca.flight_number
        LEFT JOIN passenger_complaints pc ON f.flight_number = pc.flight_number
        WHERE {where} AND f.crew_issues = 1
        GROUP BY f.flight_number
        ORDER BY crew_issues_count DESC
        LIMIT 50
    """
    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    results = [dict(zip(columns, row)) for row in rows]

    conn.close()
    return {
        "analysis": "crew_issue_impact",
        "results": results,
        "summary": {
            "flights_with_crew_issues": len(results),
            "total_crew_replacements": sum(r["crew_issues_count"] for r in results),
            "total_related_complaints": sum(r["complaint_count"] for r in results),
        },
    }


def _maintenance_delay_correlation(conn, date_from, date_to, filters):
    """Correlate maintenance events with flight delays."""
    date_conds, params = _build_date_filter("ml.start_time", date_from, date_to)
    where = " AND ".join(date_conds) if date_conds else "1=1"

    sql = f"""
        SELECT ml.log_id, ml.aircraft_reg, ml.aircraft_type, ml.maintenance_type,
               ml.description, ml.status as maintenance_status,
               ml.affected_flights,
               f.flight_number, f.delay_minutes, f.delay_reason, f.status as flight_status
        FROM maintenance_logs ml
        LEFT JOIN flights f ON ml.affected_flights LIKE '%' || f.flight_number || '%'
        WHERE {where} AND ml.affected_flights IS NOT NULL
        ORDER BY ml.start_time DESC
        LIMIT 50
    """
    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    results = [dict(zip(columns, row)) for row in rows]

    total_maintenance_events = len(set(r["log_id"] for r in results))
    affected_flights = len(set(r["flight_number"] for r in results if r["flight_number"]))
    avg_delay = 0
    delays = [r["delay_minutes"] for r in results if r["delay_minutes"] and r["delay_minutes"] > 0]
    if delays:
        avg_delay = round(sum(delays) / len(delays), 1)

    conn.close()
    return {
        "analysis": "maintenance_delay_correlation",
        "results": results,
        "summary": {
            "maintenance_events_with_affected_flights": total_maintenance_events,
            "total_affected_flights": affected_flights,
            "average_delay_of_affected_flights": avg_delay,
        },
    }
