"""
#########################################
##      created by: Al Muller
##       filename: agent/llm/mock_client.py
#########################################
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..schemas import ToolCall


@dataclass(frozen=True)
class MockPlan:
    tool_calls: list[ToolCall]
    final_answer: str
    structured_output: dict[str, Any]


@dataclass
class MockLLM:
    plan: MockPlan
    i: int = 0

    def next_action(self, *, goal: str, context: str) -> ToolCall | None:
        _ = goal
        _ = context
        if self.i >= len(self.plan.tool_calls):
            return None
        tc = self.plan.tool_calls[self.i]
        self.i += 1
        return tc

    def finalize(self) -> tuple[str, dict[str, Any]]:
        return self.plan.final_answer, self.plan.structured_output
