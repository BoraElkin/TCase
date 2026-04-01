"""Tool: get_flight_status - Query flight data with filters."""

from database.models import get_connection


def query(
    flight_number: str = None,
    origin: str = None,
    destination: str = None,
    date_from: str = None,
    date_to: str = None,
    delay_reason: str = None,
    status: str = None,
    min_delay_minutes: int = None,
    aircraft_type: str = None,
) -> dict:
    conn = get_connection()
    conditions = []
    params = []

    if flight_number:
        conditions.append("flight_number = ?")
        params.append(flight_number)
    if origin:
        conditions.append("origin = ?")
        params.append(origin)
    if destination:
        conditions.append("destination = ?")
        params.append(destination)
    if date_from:
        conditions.append("DATE(departure_time) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("DATE(departure_time) <= ?")
        params.append(date_to)
    if delay_reason:
        conditions.append("delay_reason = ?")
        params.append(delay_reason)
    if status:
        conditions.append("status = ?")
        params.append(status)
    if min_delay_minutes is not None:
        conditions.append("delay_minutes >= ?")
        params.append(min_delay_minutes)
    if aircraft_type:
        conditions.append("aircraft_type = ?")
        params.append(aircraft_type)

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM flights{where} ORDER BY departure_time DESC"

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]

    flights = [dict(zip(columns, row)) for row in rows]

    # Summary stats
    total = len(flights)
    delayed = [f for f in flights if f["status"] == "delayed"]
    cancelled = [f for f in flights if f["status"] == "cancelled"]
    avg_delay = round(sum(f["delay_minutes"] for f in delayed) / len(delayed), 1) if delayed else 0

    delay_by_reason = {}
    for f in delayed:
        r = f.get("delay_reason", "unknown")
        delay_by_reason[r] = delay_by_reason.get(r, 0) + 1

    # Limit to 50 rows
    limited = flights[:50]

    conn.close()
    return {
        "flights": limited,
        "summary": {
            "total_flights": total,
            "delayed_count": len(delayed),
            "cancelled_count": len(cancelled),
            "on_time_count": total - len(delayed) - len(cancelled),
            "average_delay_minutes": avg_delay,
            "delay_by_reason": delay_by_reason,
            "showing": len(limited),
            "total_matching": total,
        },
    }
