"""
#########################################
##      created by: Al Muller
##       filename: agent/policy.py
#########################################
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .schemas import ToolCall


@dataclass(frozen=True)
class Policy:
    max_tool_calls: int = 4
    max_web_bytes: int = 200_000
    allow_web_domains: tuple[str, ...] = ()
    deny_web_private_ips: bool = True
    safe_shell_allowlist: tuple[str, ...] = (
        "ls",
        "pwd",
        "whoami",
        "python -V",
        "python --version",
    )


_PRIVATE_IP = re.compile(
    r"^(?:localhost|127\.|10\.|172\.(?:1[6-9]|2\d|3[0-1])\.|192\.168\.)",
    re.IGNORECASE,
)


def check_tool_call(
    policy: Policy,
    tool_call: ToolCall,
    *,
    tool_calls_used: int,
) -> tuple[bool, str]:
    if tool_calls_used >= policy.max_tool_calls:
        return False, "policy: max_tool_calls exceeded"

    if tool_call.tool == "web_fetch":
        url = str(tool_call.args.get("url", ""))
        method = str(tool_call.args.get("method", "GET")).upper()
        if method != "GET":
            return False, "policy: only GET allowed for web_fetch"
        if policy.deny_web_private_ips and _PRIVATE_IP.search(url):
            return False, "policy: private/localhost fetch denied"
        if policy.allow_web_domains:
            if not any(
                url.startswith(f"https://{d}") or url.startswith(f"http://{d}")
                for d in policy.allow_web_domains
            ):
                return False, "policy: domain not allowlisted"

    if tool_call.tool == "safe_shell":
        cmd = str(tool_call.args.get("cmd", ""))
        if cmd not in policy.safe_shell_allowlist:
            return False, f"policy: shell command not allowlisted: {cmd}"

    return True, "ok"
