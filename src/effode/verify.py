"""Small-scale local checks, with optional model review when a key is set."""

from __future__ import annotations

import ast
import json
import math
import operator
import re
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from . import _deepseek

_LATEX_FRAC = re.compile(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}")
_NUMBER = re.compile(r"(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?")
_IMPLICIT = re.compile(
    r"(?<=\d)(?=[A-Za-z(])|(?<=[A-Za-z)])(?=\d)|(?<=\))(?=[A-Za-z(])"
)
_CONSTANTS = frozenset({"pi", "e"})
_FUNCS: dict[str, Callable[[float], float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "sqrt": math.sqrt,
    "log": math.log,
    "exp": math.exp,
    "abs": abs,
}
_BINOPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_UNARY: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_PROBES = (-2.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.0)
_TOL = 1e-9
_VERIFIER = (
    "You check a research claim. Use only the supplied claim, local check, and "
    "evidence. Do not invent measurements. Reply with JSON only: "
    '{"verdict":"correct"|"incorrect"|"uncertain","report":"..." }.'
)


@dataclass(frozen=True, slots=True)
class LocalCheck:
    equivalent: bool | None
    method: str
    detail: str

    def as_dict(self) -> dict[str, bool | str | None]:
        return {
            "equivalent": self.equivalent,
            "method": self.method,
            "detail": self.detail,
        }


def normalize(expression: str) -> str:
    """Turn a short LaTeX or caret expression into Python-like syntax."""
    text = (expression or "").strip().strip("$")
    text = text.replace("\\left", "").replace("\\right", "")
    text = text.replace("\\cdot", "*").replace("\\times", "*")
    text = text.replace("\u00d7", "*").replace("\u2212", "-")
    while True:
        updated = _LATEX_FRAC.sub(r"((\1)/(\2))", text)
        if updated == text:
            break
        text = updated
    text = text.replace("^", "**")
    if not (text.startswith("{") and text.endswith("}")):
        text = text.replace("{", "(").replace("}", ")")
    return _insert_implicit(text).strip()


def _insert_implicit(text: str) -> str:
    """Insert implicit multiplication without splitting scientific notation."""
    pieces: list[str] = []
    cursor = 0
    for match in _NUMBER.finditer(text):
        prefix = _IMPLICIT.sub("*", text[cursor : match.start()])
        if prefix and (prefix[-1].isalpha() or prefix[-1] == ")"):
            prefix += "*"
        pieces.append(prefix)
        pieces.append(match.group(0))
        cursor = match.end()
        if cursor < len(text) and (text[cursor].isalpha() or text[cursor] == "("):
            pieces.append("*")
    pieces.append(_IMPLICIT.sub("*", text[cursor:]))
    return "".join(pieces)


def check_equivalence(left: str, right: str) -> LocalCheck:
    """Compare two expressions with fractions, safe evaluation, and numeric probes."""
    a = normalize(left)
    b = normalize(right)
    if not a or not b:
        return LocalCheck(None, "none", "both expressions are required")
    if a == b:
        return LocalCheck(True, "literal", "normalized expressions match")
    sets = _as_sets(a, b)
    if sets is not None:
        return sets
    frac_a, frac_b = _as_fraction(a), _as_fraction(b)
    if frac_a is not None and frac_b is not None:
        equal = frac_a == frac_b
        return LocalCheck(
            equal,
            "fraction",
            f"{frac_a} {'==' if equal else '!='} {frac_b}",
        )
    try:
        tree_a, tree_b = ast.parse(a, mode="eval"), ast.parse(b, mode="eval")
        names = _names(tree_a) | _names(tree_b)
        if not names:
            value_a, value_b = _eval(tree_a, {}), _eval(tree_b, {})
            equal = _close(value_a, value_b)
            return LocalCheck(
                equal,
                "numeric",
                f"{value_a} {'==' if equal else '!='} {value_b}",
            )
        return _probe(tree_a, tree_b, names)
    except (
        SyntaxError,
        ValueError,
        TypeError,
        ZeroDivisionError,
        OverflowError,
    ) as exc:
        return LocalCheck(None, "none", f"could not evaluate locally: {exc}")


def verify_idea(
    *,
    left: str | None = None,
    right: str | None = None,
    claim: str | None = None,
    evidence: str | None = None,
    model: bool = False,
) -> dict[str, Any]:
    """Run a local check and, when asked, an optional model review."""
    pair = _pair(left, right, claim)
    local = (
        check_equivalence(*pair)
        if pair is not None
        else LocalCheck(None, "none", "no closed-form pair to compare")
    )
    result: dict[str, Any] = {
        "claim": claim,
        "left": pair[0] if pair else left,
        "right": pair[1] if pair else right,
        "local": local.as_dict(),
        "model": {"status": "skipped", "detail": "model checking was not requested"},
    }
    if not model:
        return result
    if _deepseek.api_key() is None:
        result["model"] = _deepseek.unavailable()
        return result
    result["model"] = _model_review(claim, pair, evidence, local)
    return result


def _pair(
    left: str | None, right: str | None, claim: str | None
) -> tuple[str, str] | None:
    if left and right:
        return left, right
    if left or right:
        raise ValueError("Supply both --left and --right")
    if not claim:
        raise ValueError("Supply --left and --right, or a --claim")
    for separator in (" equals ", " = ", " vs ", " versus "):
        if separator in claim:
            first, second = claim.split(separator, 1)
            if first.strip() and second.strip():
                return first.strip(), second.strip()
    return None


def _model_review(
    claim: str | None,
    pair: tuple[str, str] | None,
    evidence: str | None,
    local: LocalCheck,
) -> dict[str, str]:
    payload = {
        "claim": claim,
        "left": pair[0] if pair else None,
        "right": pair[1] if pair else None,
        "evidence": evidence,
        "local": local.as_dict(),
    }
    raw = _deepseek.complete(
        [
            {"role": "system", "content": _VERIFIER},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]
    )
    try:
        parsed = json.loads(raw)
        verdict = parsed["verdict"]
        report = parsed["report"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return {"status": "uncertain", "detail": raw}
    if verdict not in {"correct", "incorrect", "uncertain"} or not isinstance(
        report, str
    ):
        return {"status": "uncertain", "detail": raw}
    return {"status": verdict, "detail": report}


def _as_fraction(text: str) -> Fraction | None:
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def _as_sets(left: str, right: str) -> LocalCheck | None:
    if not (left.startswith("{") and left.endswith("}")):
        return None
    if not (right.startswith("{") and right.endswith("}")):
        return None
    items_a = _unique_members(
        [item.strip() for item in left[1:-1].split(",") if item.strip()]
    )
    items_b = _unique_members(
        [item.strip() for item in right[1:-1].split(",") if item.strip()]
    )
    if not items_a or not items_b:
        return LocalCheck(None, "none", "empty set expressions are not compared")
    if not _members_covered(items_a, items_b) or not _members_covered(items_b, items_a):
        return LocalCheck(False, "set", "the sets have different members")
    return LocalCheck(True, "set", "the sets contain equivalent members")


def _unique_members(items: list[str]) -> list[str]:
    unique: list[str] = []
    for item in items:
        if not any(check_equivalence(item, seen).equivalent is True for seen in unique):
            unique.append(item)
    return unique


def _members_covered(items: list[str], others: list[str]) -> bool:
    return all(
        any(check_equivalence(item, other).equivalent is True for other in others)
        for item in items
    )


def _names(tree: ast.AST) -> set[str]:
    return {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and node.id not in _CONSTANTS
    }


def _eval(tree: ast.AST, values: dict[str, float]) -> float:
    if isinstance(tree, ast.Expression):
        return _eval(tree.body, values)
    if isinstance(tree, ast.Constant) and isinstance(tree.value, int | float):
        return float(tree.value)
    if isinstance(tree, ast.Name):
        if tree.id in values:
            return values[tree.id]
        if tree.id == "pi":
            return math.pi
        if tree.id == "e":
            return math.e
        raise ValueError(f"unknown name {tree.id}")
    if isinstance(tree, ast.UnaryOp) and type(tree.op) in _UNARY:
        return float(_UNARY[type(tree.op)](_eval(tree.operand, values)))
    if isinstance(tree, ast.BinOp) and type(tree.op) in _BINOPS:
        left, right = _eval(tree.left, values), _eval(tree.right, values)
        return float(_BINOPS[type(tree.op)](left, right))
    if (
        isinstance(tree, ast.Call)
        and isinstance(tree.func, ast.Name)
        and tree.func.id in _FUNCS
        and len(tree.args) == 1
        and not tree.keywords
    ):
        return float(_FUNCS[tree.func.id](_eval(tree.args[0], values)))
    raise ValueError("expression uses unsupported syntax")


def _probe(left: ast.AST, right: ast.AST, names: set[str]) -> LocalCheck:
    ordered = sorted(names)
    compared = 0
    for index, _point in enumerate(_PROBES):
        values = {
            name: _PROBES[(index + offset * 2 + offset) % len(_PROBES)]
            for offset, name in enumerate(ordered)
        }
        try:
            delta_a, delta_b = _eval(left, values), _eval(right, values)
        except (ValueError, TypeError, ZeroDivisionError, OverflowError):
            continue
        compared += 1
        if not _close(delta_a, delta_b):
            return LocalCheck(
                False,
                "numeric-probe",
                f"sides differ at {values}: {delta_a} vs {delta_b}",
            )
    if compared < 3:
        return LocalCheck(None, "numeric-probe", "too few admissible probe points")
    return LocalCheck(
        True,
        "numeric-probe",
        f"sides agreed at {compared} probe points; this is not a proof",
    )


def _close(left: float, right: float) -> bool:
    scale = max(1.0, abs(left), abs(right))
    return abs(left - right) <= _TOL * scale
