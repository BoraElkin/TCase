"""Tool: get_ticket_cancellations - Query ticket cancellations and refund data."""

from database.models import get_connection


def query(
    flight_number: str = None,
    flight_numbers: list = None,
    cancel_reason: str = None,
    refund_status: str = None,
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
    if cancel_reason:
        conditions.append("cancel_reason = ?")
        params.append(cancel_reason)
    if refund_status:
        conditions.append("refund_status = ?")
        params.append(refund_status)
    if date_from:
        conditions.append("DATE(cancel_date) >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("DATE(cancel_date) <= ?")
        params.append(date_to)
    if customer_id:
        conditions.append("customer_id = ?")
        params.append(customer_id)

    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    sql = f"SELECT * FROM ticket_cancellations{where} ORDER BY cancel_date DESC"

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]

    cancellations = [dict(zip(columns, row)) for row in rows]

    total = len(cancellations)
    total_refund = sum(c["refund_amount"] for c in cancellations)
    by_reason = {}
    by_refund_status = {}
    for c in cancellations:
        by_reason[c["cancel_reason"]] = by_reason.get(c["cancel_reason"], 0) + 1
        by_refund_status[c["refund_status"]] = by_refund_status.get(c["refund_status"], 0) + 1

    completed_refunds = [c for c in cancellations if c["refund_status"] == "completed"]
    refund_rate = round(len(completed_refunds) / total * 100, 1) if total else 0

    limited = cancellations[:50]
    conn.close()

    return {
        "cancellations": limited,
        "summary": {
            "total_cancellations": total,
            "total_refund_amount_try": round(total_refund, 2),
            "refund_completion_rate": refund_rate,
            "by_reason": by_reason,
            "by_refund_status": by_refund_status,
            "showing": len(limited),
            "total_matching": total,
        },
    }
