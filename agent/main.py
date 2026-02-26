"""
#########################################
##      created by: Al Muller
##       filename: agent/main.py
#########################################
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import yaml

from .llm.mock_client import MockLLM, MockPlan
from .llm.openai_client import OpenAILLM
from .policy import Policy
from .runner import run_scenario
from .schemas import Scenario, ToolCall


def load_scenario(path: str) -> Scenario:
    """Load and validate a YAML scenario definition from disk."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return Scenario.model_validate(data)


def build_mock_for(scenario_id: str) -> MockLLM:
    """Return a deterministic mock plan for the requested scenario id."""
    if scenario_id == "web_summary":
        plan = MockPlan(
            tool_calls=[
                ToolCall(tool="web_fetch", args={"url": "https://example.com", "method": "GET"}),
            ],
            final_answer=(
                "Summary: Example Domain is a placeholder page used for examples and documentation."
            ),
            structured_output={
                "title": "Example Domain",
                "key_points": ["Placeholder domain for documentation examples."],
            },
        )
        return MockLLM(plan=plan)

    if scenario_id == "ticket_triage":
        plan = MockPlan(
            tool_calls=[
                ToolCall(tool="safe_shell", args={"cmd": "python -V"}),
                ToolCall(tool="calculator", args={"expression": "2**6"}),
            ],
            final_answer=(
                "Triage: Environment has Python available; likely subnetting interpretation issue. "
                "Use /26 (64 addresses, 62 usable) and validate rollout with a rollback plan."
            ),
            structured_output={
                "topic": "subnetting",
                "cidr": "/26",
                "addresses_total": 64,
                "addresses_usable": 62,
            },
        )
        return MockLLM(plan=plan)

    return MockLLM(
        plan=MockPlan(
            tool_calls=[],
            final_answer="No mock plan found.",
            structured_output={},
        )
    )


def main() -> int:
    """CLI entrypoint for mock or OpenAI-backed scenario execution."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True, help="Path to scenario YAML")
    ap.add_argument("--out", default="artifacts", help="Artifacts output directory")
    ap.add_argument("--mode", choices=["mock", "openai"], default="mock")
    ap.add_argument("--model", default=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    args = ap.parse_args()

    scenario = load_scenario(args.scenario)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    policy = Policy()

    if args.mode == "mock":
        llm = build_mock_for(scenario.id)
    else:
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise SystemExit("OPENAI_API_KEY not set")
        llm = OpenAILLM(api_key=key, model=args.model)

    res = run_scenario(scenario, llm_mode=args.mode, llm=llm, out_dir=out_dir, policy=policy)
    print(res.model_dump_json(indent=2))
    print(f"\nArtifacts written to: {out_dir / res.run_id}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
