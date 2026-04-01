"""Tool: get_maintenance_logs - Query aircraft maintenance records."""

from database.models import get_connection


def query(
    aircraft_reg: str = None,
    aircraft_type: str = None,
    maintenance_type: str = None,
    date_from: str = None,
    date_to: str = None,
    status: str = None,
    flight_number: str = None,
) -> dict:
    conn = get_connection()
    conditions = []
    params = []

    if aircraft_reg:
        conditions.append("aircraft_reg = ?")
        params.append(aircraft_reg)
    if aircraft_type:
        conditions.append("aircraft_type = ?")
        params.append(aircraft_type)
    if maintenance_type:
        conditions.append("maintenance_type = ?")
        params.append(maintenance_type)
    if date_from:
        conditions.append("DATE(start_time) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("DATE(start_time) <= ?")
        params.append(date_to)
    if status:
        conditions.append("status = ?")
        params.append(status)
    if flight_number:
        conditions.append("affected_flights LIKE ?")
        params.append(f"%{flight_number}%")

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM maintenance_logs{where} ORDER BY start_time DESC"

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]

    logs = [dict(zip(columns, row)) for row in rows]

    total = len(logs)
    by_type = {}
    by_status = {}
    for log in logs:
        by_type[log["maintenance_type"]] = by_type.get(log["maintenance_type"], 0) + 1
        by_status[log["status"]] = by_status.get(log["status"], 0) + 1

    limited = logs[:50]
    conn.close()

    return {
        "logs": limited,
        "summary": {
            "total_logs": total,
            "by_type": by_type,
            "by_status": by_status,
            "showing": len(limited),
            "total_matching": total,
        },
    }
