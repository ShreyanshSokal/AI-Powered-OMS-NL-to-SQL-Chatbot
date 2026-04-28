import logging
import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from agents.planner_agent import PlannerAgent
from agents.reasoning_agent import ReasoningAgent
from services.oms.parameter_normalizer import ParameterNormalizationError, ParameterNormalizer
from services.oms.query_validator import UnsafeQueryError
from services.oms.tool_executor import ToolExecutionError, ToolExecutor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI-Powered OMS NL-to-SQL Chatbot", version="1.0.0")
planner = PlannerAgent()
normalizer = ParameterNormalizer()
executor = ToolExecutor()
reasoner = ReasoningAgent()


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


class QueryResponse(BaseModel):
    plan: dict[str, Any]
    data: list[dict[str, Any]]
    insights: str
    summary: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query_oms(payload: QueryRequest, request: Request) -> QueryResponse:
    started = time.perf_counter()
    logger.info("OMS query received", extra={"question": payload.question, "client": request.client.host if request.client else None})

    plan = planner.create_plan(payload.question)
    if plan.get("clarification_required"):
        raise HTTPException(status_code=422, detail=plan.get("question", "Clarification required."))

    try:
        normalized_plan, data = _execute_with_single_repair(payload.question, plan)
        reasoning = reasoner.generate_insights(payload.question, normalized_plan, data)
    except (ParameterNormalizationError, ToolExecutionError) as exc:
        logger.warning("OMS query failed", exc_info=exc, extra={"plan": plan})
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UnsafeQueryError as exc:
        logger.error("Rejected unsafe query", exc_info=exc, extra={"plan": plan})
        raise HTTPException(status_code=403, detail="Unsafe query rejected by read-only validator.") from exc

    logger.info(
        "OMS query completed",
        extra={
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            "tools": [step.get("tool") for step in normalized_plan.get("steps", []) if step.get("tool")],
        },
    )
    return QueryResponse(
        plan=normalized_plan,
        data=data,
        insights=reasoning["insights"],
        summary=reasoning["summary"],
    )


def _execute_with_single_repair(question: str, plan: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        normalized_plan = normalizer.normalize_plan(plan)
        return normalized_plan, executor.execute_plan(normalized_plan)
    except (ParameterNormalizationError, ToolExecutionError) as exc:
        logger.info("Attempting one planner repair", extra={"error": str(exc), "plan": plan})
        repaired_plan = planner.repair_plan(question, plan, str(exc))
        if repaired_plan.get("clarification_required"):
            raise exc
        normalized_repaired_plan = normalizer.normalize_plan(repaired_plan)
        return normalized_repaired_plan, executor.execute_plan(normalized_repaired_plan)
