"""
#########################################
##      created by: Al Muller
##       filename: agent/tools/calculator.py
#########################################
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import Any

_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.USub,
    ast.UAdd,
    ast.Constant,
    ast.Load,
)


@dataclass(frozen=True)
class CalculatorTool:
    def run(self, *, expression: str) -> dict[str, Any]:
        expr = expression.strip()
        tree = ast.parse(expr, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, _ALLOWED_NODES):
                raise ValueError(f"Disallowed expression element: {type(node).__name__}")
        val = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, {})
        return {"expression": expr, "value": val}
