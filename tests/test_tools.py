"""
#########################################
##      created by: Al Muller
##       filename: tests/test_tools.py
#########################################
"""

import pytest

from agent.tools.calculator import CalculatorTool


def test_calculator_ok() -> None:
    t = CalculatorTool()
    out = t.run(expression="2+3*4")
    assert out["value"] == 14


def test_calculator_blocks_names() -> None:
    t = CalculatorTool()
    with pytest.raises(ValueError):
        t.run(expression="__import__('os').system('whoami')")
