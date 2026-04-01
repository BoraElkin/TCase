"""Tool: get_weather_reports - Query weather data for airports."""

from database.models import get_connection


def query(
    airport_code: str = None,
    date_from: str = None,
    date_to: str = None,
    condition: str = None,
    disruptive_only: bool = False,
) -> dict:
    conn = get_connection()
    conditions = []
    params = []

    if airport_code:
        conditions.append("airport_code = ?")
        params.append(airport_code)
    if date_from:
        conditions.append("report_date >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("report_date <= ?")
        params.append(date_to)
    if condition:
        conditions.append("condition = ?")
        params.append(condition)
    if disruptive_only:
        conditions.append("is_disruptive = 1")

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM weather_reports{where} ORDER BY report_date DESC"

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]

    reports = [dict(zip(columns, row)) for row in rows]

    total = len(reports)
    disruptive_count = sum(1 for r in reports if r["is_disruptive"])
    by_condition = {}
    for r in reports:
        by_condition[r["condition"]] = by_condition.get(r["condition"], 0) + 1

    limited = reports[:50]
    conn.close()

    return {
        "reports": limited,
        "summary": {
            "total_reports": total,
            "disruptive_days": disruptive_count,
            "by_condition": by_condition,
            "showing": len(limited),
            "total_matching": total,
        },
    }
