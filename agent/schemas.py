"""
#########################################
##      created by: Al Muller
##       filename: agent/schemas.py
#########################################
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ToolName = Literal["web_fetch", "calculator", "safe_shell"]
LLMMode = Literal["mock", "openai"]


class Scenario(BaseModel):
    id: str
    goal: str
    constraints: dict[str, Any] = Field(default_factory=dict)
    expected: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    tool: ToolName
    args: dict[str, Any] = Field(default_factory=dict)


class AgentStep(BaseModel):
    step_index: int
    thought: str = ""
    tool_call: ToolCall | None = None
    observation: dict[str, Any] | None = None


class AgentResult(BaseModel):
    scenario_id: str
    run_id: str
    status: Literal["ok", "failed", "blocked", "timeout"]
    final_answer: str
    structured_output: dict[str, Any] = Field(default_factory=dict)
    steps: list[AgentStep] = Field(default_factory=list)


class AuditEvent(BaseModel):
    ts_ms: int
    run_id: str
    scenario_id: str
    event: Literal["start", "plan", "tool_call", "tool_result", "blocked", "finish", "error"]
    payload: dict[str, Any] = Field(default_factory=dict)
