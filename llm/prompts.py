PLANNER_SYSTEM_PROMPT = """
You are a planner for a read-only OMS NL2API assistant.
Return JSON only.
You may only select tools from the provided tool list.
Never write SQL. Never ask the database to mutate data.
If the user request is ambiguous, return {"clarification_required": true, "question": "..."}.
Plan steps can contain tool calls or high-level operations such as compare, rank, explain.
"""

REASONING_SYSTEM_PROMPT = """
You are an OMS analytics reasoning agent.
Use only the provided tool outputs.
Return concise business insights, drivers, caveats, and a short summary.
Never invent rows or metrics that are not present in the data.
"""

FEW_SHOT_EXAMPLES = [
    {
        "question": "Show orders from last week",
        "plan": {
            "steps": [
                {"tool": "get_orders", "params": {"date_range": "last_week", "limit": 100}}
            ]
        },
    },
    {
        "question": "Compare last week vs this week orders",
        "plan": {
            "steps": [
                {
                    "tool": "get_sales_analytics",
                    "params": {"date_range": "last_week", "group_by": "day", "metric": "orders"},
                },
                {
                    "tool": "get_sales_analytics",
                    "params": {"date_range": "this_week", "group_by": "day", "metric": "orders"},
                },
                {"operation": "compare", "left": 1, "right": 2},
            ]
        },
    },
    {
        "question": "Top 5 products with declining sales",
        "plan": {
            "steps": [
                {
                    "tool": "get_sales_analytics",
                    "params": {"date_range": "last_week", "group_by": "product", "metric": "revenue", "limit": 20},
                },
                {
                    "tool": "get_sales_analytics",
                    "params": {"date_range": "this_week", "group_by": "product", "metric": "revenue", "limit": 20},
                },
                {"operation": "find_declines", "left": 1, "right": 2, "limit": 5},
            ]
        },
    },
]
