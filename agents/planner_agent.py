import re
from typing import Any

from llm.llm_client import LLMClient
from registry.tool_registry import describe_tools


class PlannerAgent:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    def create_plan(self, question: str) -> dict[str, Any]:
        llm_plan = self.llm_client.plan(question, describe_tools())
        if llm_plan:
            return llm_plan
        return self._heuristic_plan(question)

    def repair_plan(self, question: str, failed_plan: dict[str, Any], error: str) -> dict[str, Any]:
        repair_prompt = (
            f"{question}\n\nPrevious plan failed with error: {error}\n"
            f"Previous plan: {failed_plan}\nReturn a corrected JSON plan using available tools."
        )
        llm_plan = self.llm_client.plan(repair_prompt, describe_tools())
        if llm_plan:
            return llm_plan
        return {
            "clarification_required": True,
            "question": f"I could not safely execute that request: {error}",
        }

    def _heuristic_plan(self, question: str) -> dict[str, Any]:
        q = question.lower()
        limit = self._extract_limit(q)

        if "compare" in q and "last week" in q and "this week" in q:
            metric = "revenue" if "sales" in q or "revenue" in q else "orders"
            return {
                "steps": [
                    {
                        "tool": "get_sales_analytics",
                        "params": {"date_range": "last_week", "group_by": "day", "metric": metric},
                    },
                    {
                        "tool": "get_sales_analytics",
                        "params": {"date_range": "this_week", "group_by": "day", "metric": metric},
                    },
                    {"operation": "compare", "left": 1, "right": 2},
                ]
            }

        if "declining" in q or "decline" in q or "dropped" in q:
            group_by = "category" if "categor" in q else "product"
            return {
                "steps": [
                    {
                        "tool": "get_sales_analytics",
                        "params": {
                            "date_range": "last_week",
                            "group_by": group_by,
                            "metric": "revenue",
                            "limit": max(limit, 20),
                        },
                    },
                    {
                        "tool": "get_sales_analytics",
                        "params": {
                            "date_range": "this_week",
                            "group_by": group_by,
                            "metric": "revenue",
                            "limit": max(limit, 20),
                        },
                    },
                    {"operation": "find_declines", "left": 1, "right": 2, "limit": limit},
                ]
            }

        if "worst" in q and "categor" in q:
            return {
                "steps": [
                    {
                        "tool": "get_worst_category",
                        "params": {
                            "date_range": "this_week",
                            "metric": "revenue",
                            "limit": limit,
                        },
                    },
                    {"operation": "explain_worst_category", "source": 1},
                ]
            }

        if "order" in q:
            date_range = "last_30_days"
            if "last week" in q:
                date_range = "last_week"
            elif "this week" in q:
                date_range = "this_week"
            elif "today" in q:
                date_range = "today"
            return {
                "steps": [
                    {"tool": "get_orders", "params": {"date_range": date_range, "limit": limit}}
                ]
            }

        return {
            "clarification_required": True,
            "question": "Which OMS metric should I analyze: orders, revenue, products, or categories?",
        }

    @staticmethod
    def _extract_limit(question: str) -> int:
        match = re.search(r"\btop\s+(\d+)|\blimit\s+(\d+)|\b(\d+)\s+(products|categories|orders)", question)
        if not match:
            return 5
        value = next(group for group in match.groups()[:3] if group)
        return max(1, min(int(value), 100))
