"""Tool: get_crew_assignments - Query crew assignment data."""

from database.models import get_connection


def query(
    flight_number: str = None,
    crew_member_id: str = None,
    role: str = None,
    status: str = None,
) -> dict:
    conn = get_connection()
    conditions = []
    params = []

    if flight_number:
        conditions.append("flight_number = ?")
        params.append(flight_number)
    if crew_member_id:
        conditions.append("crew_member_id = ?")
        params.append(crew_member_id)
    if role:
        conditions.append("role = ?")
        params.append(role)
    if status:
        conditions.append("status = ?")
        params.append(status)

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM crew_assignments{where} ORDER BY flight_number"

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]

    assignments = [dict(zip(columns, row)) for row in rows]

    total = len(assignments)
    by_role = {}
    by_status = {}
    for a in assignments:
        by_role[a["role"]] = by_role.get(a["role"], 0) + 1
        by_status[a["status"]] = by_status.get(a["status"], 0) + 1

    limited = assignments[:50]
    conn.close()

    return {
        "assignments": limited,
        "summary": {
            "total_assignments": total,
            "by_role": by_role,
            "by_status": by_status,
            "showing": len(limited),
            "total_matching": total,
        },
    }
