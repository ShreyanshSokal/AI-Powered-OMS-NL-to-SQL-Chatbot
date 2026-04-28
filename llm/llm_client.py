import json
import logging
from typing import Any

from config.settings import get_settings
from llm.prompts import PLANNER_SYSTEM_PROMPT, REASONING_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    def plan(self, question: str, tools: list[dict[str, Any]]) -> dict[str, Any] | None:
        if self.settings.llm_provider.lower() != "openai" or not self.settings.openai_api_key:
            return None
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.openai_api_key)
            response = client.responses.create(
                model=self.settings.openai_model,
                input=[
                    {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
                    {"role": "user", "content": json.dumps({"tools": tools, "question": question})},
                ],
                temperature=0,
            )
            return json.loads(response.output_text)
        except Exception:
            logger.exception("LLM planning failed; falling back to heuristic planner")
            return None

    def reason(self, question: str, plan: dict[str, Any], results: list[dict[str, Any]]) -> str | None:
        if self.settings.llm_provider.lower() != "openai" or not self.settings.openai_api_key:
            return None
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.openai_api_key)
            response = client.responses.create(
                model=self.settings.openai_model,
                input=[
                    {"role": "system", "content": REASONING_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": json.dumps(
                            {"question": question, "plan": plan, "tool_outputs": results},
                            default=str,
                        ),
                    },
                ],
                temperature=0.2,
            )
            return response.output_text
        except Exception:
            logger.exception("LLM reasoning failed; falling back to deterministic reasoning")
            return None
