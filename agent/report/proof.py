"""
#########################################
##      created by: Al Muller
##       filename: agent/report/proof.py
#########################################
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..schemas import AgentResult, Scenario


@dataclass(frozen=True)
class ProofWriter:
    path: Path

    def __post_init__(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(
        self,
        scenario: Scenario,
        result: AgentResult,
        citations: list[dict[str, Any]],
    ) -> None:
        lines: list[str] = []
        lines.append("# Proof Report\n")
        lines.append(f"- Scenario: `{scenario.id}`")
        lines.append(f"- Run ID: `{result.run_id}`")
        lines.append(f"- Status: **{result.status}**\n")

        lines.append("## Goal\n")
        lines.append(scenario.goal + "\n")

        lines.append("## Constraints / Policy\n")
        if scenario.constraints:
            for k, v in scenario.constraints.items():
                lines.append(f"- {k}: `{v}`")
        else:
            lines.append("_None_")
        lines.append("")

        lines.append("## Steps\n")
        for s in result.steps:
            lines.append(f"### Step {s.step_index}")
            if s.tool_call:
                lines.append(f"- Tool: `{s.tool_call.tool}`")
                lines.append(f"- Args: `{s.tool_call.args}`")
            if s.observation:
                preview = dict(s.observation)
                if "text" in preview and isinstance(preview["text"], str):
                    preview["text"] = preview["text"][:300]
                lines.append(f"- Observation: `{preview}`")
            lines.append("")

        lines.append("## Evidence / Citations\n")
        if not citations:
            lines.append("_None_")
        else:
            for i, c in enumerate(citations, start=1):
                lines.append(f"{i}. {c.get('ref')} - {c.get('note', '')}")
        lines.append("")

        lines.append("## Final Answer\n")
        lines.append(result.final_answer.strip() + "\n")

        lines.append("## Structured Output\n")
        lines.append(f"`{result.structured_output}`\n")

        self.path.write_text("\n".join(lines), encoding="utf-8")
