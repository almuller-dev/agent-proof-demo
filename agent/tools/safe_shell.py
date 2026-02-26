"""
#########################################
##      created by: Al Muller
##       filename: agent/tools/safe_shell.py
#########################################
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SafeShellTool:
    timeout_s: float = 10.0

    def run(self, *, cmd: str) -> dict[str, Any]:
        parts = cmd.split()
        p = subprocess.run(
            parts,
            capture_output=True,
            text=True,
            timeout=self.timeout_s,
            check=False,
        )
        return {
            "cmd": cmd,
            "returncode": p.returncode,
            "stdout": p.stdout[:4000],
            "stderr": p.stderr[:4000],
        }
