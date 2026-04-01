"""Tool: get_passenger_complaints - Query passenger complaints with filters."""

from database.models import get_connection


def query(
    flight_number: str = None,
    flight_numbers: list = None,
    category: str = None,
    status: str = None,
    priority: str = None,
    date_from: str = None,
    date_to: str = None,
    customer_id: str = None,
) -> dict:
    conn = get_connection()
    conditions = []
    params = []

    if flight_number:
        conditions.append("flight_number = ?")
        params.append(flight_number)
    if flight_numbers:
        placeholders = ",".join("?" for _ in flight_numbers)
        conditions.append(f"flight_number IN ({placeholders})")
        params.extend(flight_numbers)
    if category:
        conditions.append("category = ?")
        params.append(category)
    if status:
        conditions.append("status = ?")
        params.append(status)
    if priority:
        conditions.append("priority = ?")
        params.append(priority)
    if date_from:
        conditions.append("DATE(created_at) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("DATE(created_at) <= ?")
        params.append(date_to)
    if customer_id:
        conditions.append("customer_id = ?")
        params.append(customer_id)

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM passenger_complaints{where} ORDER BY created_at DESC"

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]

    complaints = [dict(zip(columns, row)) for row in rows]

    # Summary
    total = len(complaints)
    by_category = {}
    by_status = {}
    by_priority = {}
    for c in complaints:
        by_category[c["category"]] = by_category.get(c["category"], 0) + 1
        by_status[c["status"]] = by_status.get(c["status"], 0) + 1
        by_priority[c["priority"]] = by_priority.get(c["priority"], 0) + 1

    limited = complaints[:50]
    conn.close()

    return {
        "complaints": limited,
        "summary": {
            "total_complaints": total,
            "by_category": by_category,
            "by_status": by_status,
            "by_priority": by_priority,
            "showing": len(limited),
            "total_matching": total,
        },
    }
