from typing import Any

from db.read_replica_connection import execute_read_query


GROUP_BY_SQL = {
    "day": "DATE(o.order_date)",
    "product": "pr.name",
    "category": "pr.category",
    "status": "o.status",
    "customer": "u.email",
}

METRIC_SQL = {
    "revenue": "COALESCE(SUM(oi.quantity * oi.unit_price), 0)",
    "orders": "COUNT(DISTINCT o.id)",
    "units": "COALESCE(SUM(oi.quantity), 0)",
    "aov": "COALESCE(SUM(oi.quantity * oi.unit_price) / NULLIF(COUNT(DISTINCT o.id), 0), 0)",
}


def get_sales_analytics(
    group_by: str,
    metric: str,
    start_date: str,
    end_date: str,
    limit: int = 50,
) -> list[dict[str, Any]]:
    group_expr = _allowlisted("group_by", group_by, GROUP_BY_SQL)
    metric_expr = _allowlisted("metric", metric, METRIC_SQL)
    query = f"""
        SELECT
            {group_expr} AS dimension,
            {metric_expr} AS metric_value,
            COUNT(DISTINCT o.id) AS order_count,
            COALESCE(SUM(oi.quantity), 0) AS units_sold,
            COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
        FROM orders o
        JOIN users u ON u.id = o.user_id
        JOIN order_items oi ON oi.order_id = o.id
        JOIN products pr ON pr.id = oi.product_id
        WHERE o.order_date >= :start_date
          AND o.order_date < (:end_date::date + INTERVAL '1 day')
          AND o.status NOT IN ('cancelled', 'returned')
        GROUP BY {group_expr}
        ORDER BY metric_value DESC
    """
    return execute_read_query(
        query,
        {"start_date": start_date, "end_date": end_date},
        limit=limit,
    )


def get_worst_category(
    metric: str,
    start_date: str,
    end_date: str,
    limit: int = 5,
) -> list[dict[str, Any]]:
    metric_expr = _allowlisted("metric", metric, METRIC_SQL)
    query = f"""
        SELECT
            pr.category AS category,
            {metric_expr} AS metric_value,
            COUNT(DISTINCT o.id) AS order_count,
            COALESCE(SUM(oi.quantity), 0) AS units_sold,
            COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue,
            COALESCE(SUM(CASE WHEN i.quantity_available <= i.reorder_threshold THEN 1 ELSE 0 END), 0) AS low_stock_signals
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.id
        JOIN products pr ON pr.id = oi.product_id
        LEFT JOIN inventory i ON i.product_id = pr.id
        WHERE o.order_date >= :start_date
          AND o.order_date < (:end_date::date + INTERVAL '1 day')
          AND o.status NOT IN ('cancelled', 'returned')
        GROUP BY pr.category
        ORDER BY metric_value ASC
    """
    return execute_read_query(
        query,
        {"start_date": start_date, "end_date": end_date},
        limit=limit,
    )


def _allowlisted(name: str, value: str, allowed: dict[str, str]) -> str:
    if value not in allowed:
        raise ValueError(f"Unsupported {name}: {value}")
    return allowed[value]
