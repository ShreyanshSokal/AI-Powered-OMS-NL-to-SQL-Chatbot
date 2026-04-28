from decimal import Decimal
from typing import Any

from llm.llm_client import LLMClient


class ReasoningAgent:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    def generate_insights(
        self,
        question: str,
        plan: dict[str, Any],
        results: list[dict[str, Any]],
    ) -> dict[str, str]:
        llm_text = self.llm_client.reason(question, plan, results)
        if llm_text:
            return {"insights": llm_text, "summary": llm_text.splitlines()[0][:240]}
        return self._deterministic_reasoning(plan, results)

    def _deterministic_reasoning(self, plan: dict[str, Any], results: list[dict[str, Any]]) -> dict[str, str]:
        operations = [step.get("operation") for step in plan.get("steps", []) if step.get("operation")]
        if "compare" in operations and len(results) >= 2:
            return self._compare(results[0], results[1])
        if "find_declines" in operations and len(results) >= 2:
            return self._declines(results[0], results[1], plan)
        if "explain_worst_category" in operations and results:
            return self._worst_category(results[0])

        total_rows = sum(result.get("rows", 0) for result in results)
        return {
            "summary": f"Returned {total_rows} OMS records.",
            "insights": f"The query completed successfully and returned {total_rows} rows across {len(results)} tool step(s).",
        }

    def _compare(self, left: dict[str, Any], right: dict[str, Any]) -> dict[str, str]:
        left_total = self._sum_metric(left.get("data", []))
        right_total = self._sum_metric(right.get("data", []))
        delta = right_total - left_total
        pct = (delta / left_total * Decimal("100")) if left_total else Decimal("0")
        direction = "up" if delta > 0 else "down" if delta < 0 else "flat"
        return {
            "summary": f"This week is {direction} by {abs(pct):.1f}% versus last week.",
            "insights": (
                f"Last week total was {left_total:.2f}; this week total is {right_total:.2f}. "
                f"The absolute change is {delta:.2f}, or {pct:.1f}%. Review the day-level rows in data for the largest swing."
            ),
        }

    def _declines(self, left: dict[str, Any], right: dict[str, Any], plan: dict[str, Any]) -> dict[str, str]:
        limit = 5
        for step in plan.get("steps", []):
            if step.get("operation") == "find_declines":
                limit = int(step.get("limit", limit))
        previous = {row["dimension"]: Decimal(str(row["metric_value"])) for row in left.get("data", [])}
        current = {row["dimension"]: Decimal(str(row["metric_value"])) for row in right.get("data", [])}
        declines = []
        for key, previous_value in previous.items():
            current_value = current.get(key, Decimal("0"))
            delta = current_value - previous_value
            if delta < 0:
                pct = (delta / previous_value * Decimal("100")) if previous_value else Decimal("0")
                declines.append((key, previous_value, current_value, delta, pct))
        declines.sort(key=lambda item: item[3])
        top = declines[:limit]
        if not top:
            return {"summary": "No declining items were found.", "insights": "No products or categories declined in the compared periods."}
        lines = [
            f"{name}: {prev:.2f} to {curr:.2f} ({pct:.1f}%)"
            for name, prev, curr, _, pct in top
        ]
        return {
            "summary": f"Found {len(top)} declining item(s).",
            "insights": "Largest declines: " + "; ".join(lines),
        }

    def _worst_category(self, result: dict[str, Any]) -> dict[str, str]:
        rows = result.get("data", [])
        if not rows:
            return {"summary": "No category data found.", "insights": "No completed order data was available for the requested period."}
        row = rows[0]
        reason = "low revenue"
        if row.get("low_stock_signals", 0):
            reason += f" with {row['low_stock_signals']} low-stock signal(s)"
        return {
            "summary": f"Worst category: {row['category']}.",
            "insights": (
                f"{row['category']} is currently the weakest category by the selected metric "
                f"({row['metric_value']}). Likely driver: {reason}. Orders: {row['order_count']}, "
                f"units sold: {row['units_sold']}, revenue: {row['revenue']}."
            ),
        }

    @staticmethod
    def _sum_metric(rows: list[dict[str, Any]]) -> Decimal:
        return sum((Decimal(str(row.get("metric_value", 0))) for row in rows), Decimal("0"))
