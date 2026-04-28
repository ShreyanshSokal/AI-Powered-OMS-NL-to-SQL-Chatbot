from typing import Any

from db.read_replica_connection import execute_read_query


def get_orders(
    start_date: str,
    end_date: str,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, Any]]:
    query = """
        SELECT
            o.id AS order_id,
            o.order_number,
            o.order_date,
            o.status,
            o.total_amount,
            o.currency,
            u.id AS user_id,
            u.email AS customer_email,
            u.full_name AS customer_name,
            p.status AS payment_status
        FROM orders o
        JOIN users u ON u.id = o.user_id
        LEFT JOIN payments p ON p.order_id = o.id
        WHERE o.order_date >= :start_date
          AND o.order_date < (:end_date::date + INTERVAL '1 day')
          AND (:status IS NULL OR o.status = :status)
        ORDER BY o.order_date DESC
        OFFSET :offset
    """
    return execute_read_query(
        query,
        {
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
            "offset": offset,
        },
        limit=limit,
    )
