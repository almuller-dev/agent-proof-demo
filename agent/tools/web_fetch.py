"""
#########################################
##      created by: Al Muller
##       filename: agent/tools/web_fetch.py
#########################################
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class WebFetchTool:
    timeout_s: float = 20.0

    def run(self, *, url: str, method: str = "GET", max_bytes: int = 200_000) -> dict[str, Any]:
        method = method.upper()
        with httpx.Client(timeout=self.timeout_s, follow_redirects=True) as client:
            r = client.request(method, url)
            r.raise_for_status()
            content = r.content[:max_bytes]
            try:
                text = content.decode("utf-8", errors="replace")
            except Exception:
                text = repr(content[:500])
        return {
            "url": str(r.url),
            "status_code": r.status_code,
            "headers": {"content-type": r.headers.get("content-type", "")},
            "text": text,
            "truncated": len(r.content) > max_bytes,
        }
