"""
#########################################
##      created by: Al Muller
##       filename: agent/runner.py
#########################################
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .policy import Policy, check_tool_call
from .report.audit import AuditLogger, now_ms
from .report.proof import ProofWriter
from .schemas import AgentResult, AgentStep, AuditEvent, Scenario, ToolCall
from .tools.calculator import CalculatorTool
from .tools.safe_shell import SafeShellTool
from .tools.web_fetch import WebFetchTool


@dataclass
class ToolRegistry:
    """Registry that maps tool calls to concrete tool implementations."""

    web: WebFetchTool
    calc: CalculatorTool
    shell: SafeShellTool

    def run(self, call: ToolCall, *, policy: Policy) -> dict[str, Any]:
        """Execute a validated tool call with runtime policy parameters."""
        if call.tool == "web_fetch":
            return self.web.run(
                url=str(call.args["url"]),
                method=str(call.args.get("method", "GET")),
                max_bytes=policy.max_web_bytes,
            )
        if call.tool == "calculator":
            return self.calc.run(expression=str(call.args["expression"]))
        if call.tool == "safe_shell":
            return self.shell.run(cmd=str(call.args["cmd"]))
        raise ValueError(f"Unknown tool: {call.tool}")


@dataclass(frozen=True)
class MockWebFetchTool:
    """Offline web tool used in mock mode to keep runs deterministic."""

    def run(self, *, url: str, method: str = "GET", max_bytes: int = 200_000) -> dict[str, Any]:
        """Return canned HTML output for deterministic proof generation."""
        _ = method
        text = "<html><head><title>Example Domain</title></head><body>Example Domain</body></html>"
        return {
            "url": url,
            "status_code": 200,
            "headers": {"content-type": "text/html"},
            "text": text[:max_bytes],
            "truncated": len(text) > max_bytes,
        }


def new_run_id() -> str:
    """Create a unique run identifier for artifact directory naming."""
    return uuid.uuid4().hex


def _scenario_policy(base: Policy, scenario: Scenario) -> Policy:
    """Derive runtime policy overrides from scenario constraints."""
    max_calls = int(scenario.constraints.get("max_tool_calls", base.max_tool_calls))
    return replace(base, max_tool_calls=max_calls)


def run_scenario(
    scenario: Scenario,
    *,
    llm_mode: str,
    llm: Any,
    out_dir: Path,
    policy: Policy,
) -> AgentResult:
    """Run one scenario loop and emit audit, proof, and structured result artifacts."""
    run_id = new_run_id()
    run_dir = out_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    runtime_policy = _scenario_policy(policy, scenario)

    audit = AuditLogger(run_dir / "audit.jsonl")
    proof = ProofWriter(run_dir / "proof.md")
    result_path = run_dir / "result.json"

    web_tool = MockWebFetchTool() if llm_mode == "mock" else WebFetchTool()
    tools = ToolRegistry(web=web_tool, calc=CalculatorTool(), shell=SafeShellTool())

    citations: list[dict[str, Any]] = []
    steps: list[AgentStep] = []

    audit.write(
        AuditEvent(
            ts_ms=now_ms(),
            run_id=run_id,
            scenario_id=scenario.id,
            event="start",
            payload={"mode": llm_mode},
        )
    )

    context = ""
    tool_calls_used = 0

    status = "ok"
    final_answer = ""
    structured_output: dict[str, Any] = {}

    for step_idx in range(runtime_policy.max_tool_calls + 2):
        if llm_mode == "mock":
            tc = llm.next_action(goal=scenario.goal, context=context)
            if tc is None:
                final_answer, structured_output = llm.finalize()
                break
            decision_obj = {
                "tool_call": tc.model_dump(),
                "final_answer": None,
                "structured_output": None,
            }
        else:
            decision_obj = llm.decide(goal=scenario.goal, context=context)
            tc = llm.parse_tool_call(decision_obj)
            if tc is None:
                final_answer, structured_output = llm.parse_final(decision_obj)
                break

        audit.write(
            AuditEvent(
                ts_ms=now_ms(),
                run_id=run_id,
                scenario_id=scenario.id,
                event="plan",
                payload=decision_obj,
            )
        )

        if tc is None:
            final_answer = ""
            structured_output = {}
            status = "failed"
            break

        ok, why = check_tool_call(runtime_policy, tc, tool_calls_used=tool_calls_used)
        if not ok:
            status = "blocked"
            audit.write(
                AuditEvent(
                    ts_ms=now_ms(),
                    run_id=run_id,
                    scenario_id=scenario.id,
                    event="blocked",
                    payload={"reason": why, "tool_call": tc.model_dump()},
                )
            )
            steps.append(AgentStep(step_index=step_idx, tool_call=tc, observation={"blocked": why}))
            break

        tool_calls_used += 1
        audit.write(
            AuditEvent(
                ts_ms=now_ms(),
                run_id=run_id,
                scenario_id=scenario.id,
                event="tool_call",
                payload=tc.model_dump(),
            )
        )

        try:
            obs = tools.run(tc, policy=runtime_policy)
        except Exception as e:
            status = "failed"
            audit.write(
                AuditEvent(
                    ts_ms=now_ms(),
                    run_id=run_id,
                    scenario_id=scenario.id,
                    event="error",
                    payload={"error": str(e), "tool_call": tc.model_dump()},
                )
            )
            steps.append(
                AgentStep(
                    step_index=step_idx,
                    tool_call=tc,
                    observation={"error": str(e)},
                )
            )
            break

        audit.write(
            AuditEvent(
                ts_ms=now_ms(),
                run_id=run_id,
                scenario_id=scenario.id,
                event="tool_result",
                payload=obs,
            )
        )

        if tc.tool == "web_fetch":
            citations.append(
                {
                    "ref": obs.get("url"),
                    "note": f"HTTP {obs.get('status_code')}, truncated={obs.get('truncated')}",
                }
            )
            context += f"\n[WEB_FETCH url={obs.get('url')}]\n{(obs.get('text') or '')[:1200]}\n"
        elif tc.tool == "calculator":
            context += f"\n[CALC]\n{obs}\n"
        elif tc.tool == "safe_shell":
            context += (
                f"\n[SHELL cmd={obs.get('cmd')}]\n"
                f"stdout:\n{(obs.get('stdout') or '')[:800]}\n"
                f"stderr:\n{(obs.get('stderr') or '')[:400]}\n"
            )

        steps.append(AgentStep(step_index=step_idx, tool_call=tc, observation=obs))

    if not final_answer and status == "ok":
        status = "failed"
        final_answer = "Agent did not produce a final answer within the step budget."

    res = AgentResult(
        scenario_id=scenario.id,
        run_id=run_id,
        status=status,
        final_answer=final_answer,
        structured_output=structured_output,
        steps=steps,
    )

    result_path.write_text(res.model_dump_json(indent=2), encoding="utf-8")
    proof.write(scenario, res, citations)

    audit.write(
        AuditEvent(
            ts_ms=now_ms(),
            run_id=run_id,
            scenario_id=scenario.id,
            event="finish",
            payload={"status": status},
        )
    )
    return res
