"""Precise mathematical computation using sympy."""

from __future__ import annotations

import asyncio
import signal
from typing import Any

from claude_agent_sdk import tool

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "expression": {
            "type": "string",
            "description": (
                "Mathematical expression to evaluate. Supports arithmetic, "
                "sqrt, log, sin/cos/tan, factorial, integrate, diff, simplify, "
                "solve. Examples: 'sqrt(2) + 3**4', 'integrate(x**2, x)', "
                "'factorial(10)', 'solve(x**2 - 4, x)'"
            ),
        },
    },
    "required": ["expression"],
}

_TIMEOUT = 5  # seconds


def _compute_sync(expression: str) -> str:
    """Parse and evaluate a sympy expression."""
    import sympy
    from sympy.parsing.sympy_parser import (
        convert_xor,
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )

    namespace = {
        "sqrt": sympy.sqrt,
        "log": sympy.log,
        "ln": sympy.ln,
        "sin": sympy.sin,
        "cos": sympy.cos,
        "tan": sympy.tan,
        "asin": sympy.asin,
        "acos": sympy.acos,
        "atan": sympy.atan,
        "exp": sympy.exp,
        "factorial": sympy.factorial,
        "abs": sympy.Abs,
        "pi": sympy.pi,
        "e": sympy.E,
        "oo": sympy.oo,
        "I": sympy.I,
        "integrate": sympy.integrate,
        "diff": sympy.diff,
        "simplify": sympy.simplify,
        "expand": sympy.expand,
        "factor": sympy.factor,
        "solve": sympy.solve,
        "limit": sympy.limit,
        "Sum": sympy.Sum,
        "Product": sympy.Product,
        "x": sympy.Symbol("x"),
        "y": sympy.Symbol("y"),
        "z": sympy.Symbol("z"),
        "n": sympy.Symbol("n"),
        "t": sympy.Symbol("t"),
    }

    transformations = standard_transformations + (
        implicit_multiplication_application,
        convert_xor,
    )

    result = parse_expr(expression, local_dict=namespace, transformations=transformations)

    lines = [f"Result: {result}"]

    # Try numeric evaluation
    try:
        numeric = float(result)
        if numeric != float("inf") and numeric == numeric:  # not inf, not nan
            lines.append(f"Decimal: {numeric:.10g}")
    except (TypeError, ValueError, OverflowError):
        try:
            evaled = result.evalf()
            if evaled.is_number:
                lines.append(f"Decimal: {evaled}")
        except Exception:
            pass

    return "\n".join(lines)


@tool(
    name="calculate",
    description=(
        "Evaluate a mathematical expression precisely using sympy. "
        "Supports arithmetic, algebra, calculus (integrate, diff), "
        "trig functions, factorials, solving equations, and more. "
        "Use this instead of mental math for any non-trivial computation."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True},
)
async def calculate(params: dict[str, Any]) -> dict[str, Any]:
    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(_compute_sync, params["expression"]),
            timeout=_TIMEOUT,
        )
        return {"content": [{"type": "text", "text": result}]}

    except asyncio.TimeoutError:
        return {
            "content": [{"type": "text", "text": "Computation timed out (5s limit)."}],
            "isError": True,
        }
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Calculation failed: {exc}"}],
            "isError": True,
        }
