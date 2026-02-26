"""
#########################################
##      created by: Al Muller
##       filename: agent/llm/openai_client.py
#########################################
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from ..schemas import ToolCall

SYSTEM = """You are a tool-using agent.

You must respond with STRICT JSON only.

Schema:
{
  "tool_call": {"tool": "web_fetch|calculator|safe_shell", "args": {...}} | null,
  "final_answer": string | null,
  "structured_output": object | null
}

Rules:
- If you need a tool, set tool_call and set final_answer=null.
- If done, set tool_call=null and provide final_answer + structured_output.
- Keep args minimal and valid.
"""


@dataclass
class OpenAILLM:
    api_key: str
    model: str = "gpt-4o-mini"

    def __post_init__(self) -> None:
        self.client = OpenAI(api_key=self.api_key)

    def decide(self, *, goal: str, context: str) -> dict[str, Any]:
        prompt = f"GOAL:\n{goal}\n\nCONTEXT:\n{context}\n"
        resp = self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
        )
        txt = (resp.output_text or "").strip()
        return json.loads(txt)

    def parse_tool_call(self, obj: dict[str, Any]) -> ToolCall | None:
        tc = obj.get("tool_call")
        if tc is None:
            return None
        return ToolCall(tool=tc["tool"], args=tc.get("args", {}))

    def parse_final(self, obj: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        return str(obj.get("final_answer") or ""), dict(obj.get("structured_output") or {})
