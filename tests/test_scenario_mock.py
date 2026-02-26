"""
#########################################
##      created by: Al Muller
##       filename: tests/test_scenario_mock.py
#########################################
"""

from pathlib import Path

from agent.main import build_mock_for
from agent.policy import Policy
from agent.runner import run_scenario
from agent.schemas import Scenario


def test_mock_web_summary(tmp_path: Path, monkeypatch) -> None:
    from agent.tools.web_fetch import WebFetchTool

    def fake_run(self, *, url: str, method: str = "GET", max_bytes: int = 200_000):
        _ = self
        _ = method
        _ = max_bytes
        return {
            "url": url,
            "status_code": 200,
            "headers": {"content-type": "text/html"},
            "text": "<html><title>Example Domain</title></html>",
            "truncated": False,
        }

    monkeypatch.setattr(WebFetchTool, "run", fake_run)

    scenario = Scenario.model_validate(
        {
            "id": "web_summary",
            "goal": "Fetch and summarize.",
            "constraints": {"max_tool_calls": 4},
            "expected": {},
        }
    )
    llm = build_mock_for("web_summary")
    res = run_scenario(scenario, llm_mode="mock", llm=llm, out_dir=tmp_path, policy=Policy())
    assert res.status == "ok"

    run_dir = tmp_path / res.run_id
    assert (run_dir / "proof.md").exists()
    assert (run_dir / "audit.jsonl").exists()
    assert (run_dir / "result.json").exists()
