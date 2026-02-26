"""
#########################################
##      created by: Al Muller
##       filename: agent/report/audit.py
#########################################
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from ..schemas import AuditEvent


def now_ms() -> int:
    return int(time.time() * 1000)


@dataclass(frozen=True)
class AuditLogger:
    path: Path

    def __post_init__(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, ev: AuditEvent) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(ev.model_dump_json() + "\n")
