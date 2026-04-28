import logging
import time
from typing import Any

from registry.tool_registry import get_tool

logger = logging.getLogger(__name__)


class ToolExecutionError(RuntimeError):
    pass


class ToolExecutor:
    def execute_plan(self, plan: dict[str, Any]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for index, step in enumerate(plan.get("steps", []), start=1):
            if "tool" not in step:
                results.append({"step": index, "operation": step.get("operation"), "result": None})
                continue
            tool_name = step["tool"]
            params = step.get("params", {})
            started = time.perf_counter()
            try:
                tool = get_tool(tool_name)
                data = tool.handler(**params)
            except Exception as exc:
                logger.exception("Tool execution failed", extra={"tool": tool_name})
                raise ToolExecutionError(f"{tool_name} failed: {exc}") from exc

            results.append(
                {
                    "step": index,
                    "tool": tool_name,
                    "params": params,
                    "rows": len(data),
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                    "data": data,
                }
            )
        return results
