"""
#########################################
##      created by: Al Muller
##       filename: tests/test_policy.py
#########################################
"""

from agent.policy import Policy, check_tool_call
from agent.schemas import ToolCall


def test_policy_blocks_post() -> None:
    pol = Policy()
    ok, why = check_tool_call(
        pol,
        ToolCall(tool="web_fetch", args={"url": "https://example.com", "method": "POST"}),
        tool_calls_used=0,
    )
    assert not ok
    assert "only GET" in why


def test_policy_blocks_shell_not_allowlisted() -> None:
    pol = Policy()
    ok, why = check_tool_call(
        pol,
        ToolCall(tool="safe_shell", args={"cmd": "rm -rf /"}),
        tool_calls_used=0,
    )
    assert not ok
    assert "not allowlisted" in why
