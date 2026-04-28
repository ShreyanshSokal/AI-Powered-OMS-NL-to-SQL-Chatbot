import re
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from config.settings import get_settings


DATE_RANGE_RE = re.compile(r"(?P<start>\d{4}-\d{2}-\d{2})\s*(to|through|-)\s*(?P<end>\d{4}-\d{2}-\d{2})")


class ParameterNormalizationError(ValueError):
    pass


class ParameterNormalizer:
    def __init__(self, today: date | None = None) -> None:
        settings = get_settings()
        self.today = today or datetime.now(ZoneInfo(settings.app_timezone)).date()

    def normalize_plan(self, plan: dict[str, Any]) -> dict[str, Any]:
        normalized_steps = []
        for step in plan.get("steps", []):
            if "tool" not in step:
                normalized_steps.append(step)
                continue
            params = dict(step.get("params", {}))
            normalized_steps.append({**step, "params": self.normalize_params(params)})
        return {**plan, "steps": normalized_steps}

    def normalize_params(self, params: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(params)
        date_range = normalized.pop("date_range", None)
        if date_range and ("start_date" not in normalized or "end_date" not in normalized):
            start_date, end_date = self.resolve_date_range(str(date_range))
            normalized["start_date"] = start_date.isoformat()
            normalized["end_date"] = end_date.isoformat()

        if "limit" in normalized:
            normalized["limit"] = max(1, min(int(normalized["limit"]), 100))

        if "group_by" in normalized and isinstance(normalized["group_by"], str):
            normalized["group_by"] = normalized["group_by"].lower()

        if "metric" in normalized and isinstance(normalized["metric"], str):
            normalized["metric"] = normalized["metric"].lower()

        return normalized

    def resolve_date_range(self, value: str) -> tuple[date, date]:
        value = value.strip().lower()
        match = DATE_RANGE_RE.search(value)
        if match:
            return date.fromisoformat(match.group("start")), date.fromisoformat(match.group("end"))

        week_start = self.today - timedelta(days=self.today.weekday())
        if value in {"today"}:
            return self.today, self.today
        if value in {"yesterday"}:
            yesterday = self.today - timedelta(days=1)
            return yesterday, yesterday
        if value in {"this_week", "this week"}:
            return week_start, self.today
        if value in {"last_week", "last week", "previous week"}:
            start = week_start - timedelta(days=7)
            end = week_start - timedelta(days=1)
            return start, end
        if value in {"last_7_days", "last 7 days"}:
            return self.today - timedelta(days=6), self.today
        if value in {"last_30_days", "last 30 days"}:
            return self.today - timedelta(days=29), self.today
        if value in {"this_month", "this month"}:
            return self.today.replace(day=1), self.today
        if value in {"last_month", "last month"}:
            first_this_month = self.today.replace(day=1)
            last_month_end = first_this_month - timedelta(days=1)
            return last_month_end.replace(day=1), last_month_end

        raise ParameterNormalizationError(f"Unsupported date range: {value}")
