from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from tools.analytics import get_sales_analytics, get_worst_category
from tools.orders import get_orders


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    params: dict[str, Any]
    handler: Callable[..., list[dict[str, Any]]]


TOOLS: dict[str, ToolDefinition] = {
    "get_orders": ToolDefinition(
        name="get_orders",
        description="Fetch orders with optional date, status, customer, and pagination filters.",
        params={
            "start_date": "YYYY-MM-DD",
            "end_date": "YYYY-MM-DD",
            "status": "optional order status",
            "limit": "optional integer",
            "offset": "optional integer",
        },
        handler=get_orders,
    ),
    "get_sales_analytics": ToolDefinition(
        name="get_sales_analytics",
        description="Aggregate OMS sales metrics by day, product, category, status, or customer.",
        params={
            "group_by": "day|product|category|status|customer",
            "metric": "revenue|orders|units|aov",
            "start_date": "YYYY-MM-DD",
            "end_date": "YYYY-MM-DD",
            "limit": "optional integer",
        },
        handler=get_sales_analytics,
    ),
    "get_worst_category": ToolDefinition(
        name="get_worst_category",
        description="Find the lowest-performing product categories for a date range.",
        params={
            "metric": "revenue|orders|units",
            "start_date": "YYYY-MM-DD",
            "end_date": "YYYY-MM-DD",
            "limit": "optional integer",
        },
        handler=get_worst_category,
    ),
}


def describe_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "params": tool.params,
        }
        for tool in TOOLS.values()
    ]


def get_tool(name: str) -> ToolDefinition:
    if name not in TOOLS:
        raise KeyError(f"Unknown tool: {name}")
    return TOOLS[name]
