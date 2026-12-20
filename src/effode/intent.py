"""Choose explanation and computation, or workspace work, for one request."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

Mode = Literal["mat", "opt"]
Source = Literal["user", "auto"]

_CHANGE = re.compile(
    r"\b(?:edit|modify|change|update|fix|refactor|rewrite|rename|move|delete|"
    r"implement|create|write|save|export|run|commit|patch)\b"
    r".{0,50}\b(?:file|files|folder|directory|repo|project|code|script|"
    r"workspace|notebook|dataset)\b",
    re.IGNORECASE,
)
_OWNED = re.compile(
    r"\b(?:my|our|this|these|the attached)\s+"
    r"(?:file|files|folder|code|script|project|repo|notebook|dataset)\b",
    re.IGNORECASE,
)
_PATH = re.compile(
    r"(?:[\w.-]+/)+[\w.-]+|\b[\w-]+\.(?:py|md|json|toml|csv|tex|txt)\b",
    re.IGNORECASE,
)
_EXPLAIN = re.compile(
    r"^\s*(?:what|why|how|when|where|which|explain|describe|define|prove|"
    r"derive|compare|summarize|brainstorm|check|verify)\b|[?]\s*$",
    re.IGNORECASE,
)
_GREETING = re.compile(
    r"^\s*(?:hi|hello|hey|thanks|thank you|ok|okay)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class IntentDecision:
    """Mat explains and computes. Opt is workspace work in the research project."""

    mode: Mode
    source: Source
    reason: str
    confidence: float = 1.0

    def as_dict(self) -> dict[str, str | float]:
        return {
            "mode": self.mode,
            "source": self.source,
            "reason": self.reason,
            "confidence": self.confidence,
        }


def classify(
    text: str,
    *,
    workspace_files: Iterable[str] = (),
    previous: Mode | None = None,
) -> IntentDecision:
    """Pick Mat or Opt from the request. Thin evidence keeps the previous mode."""
    text = text or ""
    opt = 0.0
    mat = 0.0
    why_opt: list[str] = []
    why_mat: list[str] = []
    if _CHANGE.search(text):
        opt += 2
        why_opt.append("asks to change files or code")
    if _OWNED.search(text):
        opt += 1
        why_opt.append("refers to the researcher's own files or code")
    names = {str(name).rsplit("/", 1)[-1].lower() for name in workspace_files if name}
    lowered = text.lower()
    if _PATH.search(text) or any(name and name in lowered for name in names):
        opt += 1
        why_opt.append("names a file or path")
    if _EXPLAIN.search(text.strip()):
        mat += 1.5
        why_mat.append("asks a question or for an explanation")
    if _GREETING.search(text):
        mat += 2
        why_mat.append("is conversation")
    margin = opt - mat
    if margin >= 1:
        return IntentDecision(
            "opt", "auto", "; ".join(why_opt), min(1.0, 0.5 + margin / 4)
        )
    if margin <= -1 or (mat and not opt):
        reason = "; ".join(why_mat) or "conversation"
        return IntentDecision("mat", "auto", reason, min(1.0, 0.5 - margin / 4))
    if previous is not None:
        return IntentDecision(
            previous, "auto", "continues the previous turn's mode", 0.5
        )
    if opt:
        return IntentDecision("opt", "auto", "; ".join(why_opt), 0.5)
    return IntentDecision("mat", "auto", "no request to change files", 0.5)


def decide(
    requested: str | None,
    text: str,
    *,
    workspace_files: Iterable[str] = (),
    previous: Mode | None = None,
) -> IntentDecision:
    """Honor an explicit Mat or Opt choice. Otherwise classify the request."""
    if requested == "mat":
        return IntentDecision("mat", "user", "chosen on the command line")
    if requested == "opt":
        return IntentDecision("opt", "user", "chosen on the command line")
    if requested not in {None, "auto"}:
        raise ValueError("Mode must be auto, mat, or opt")
    return classify(text, workspace_files=workspace_files, previous=previous)


def mode_note(decision: IntentDecision) -> str:
    """Short guidance for the chosen mode. This command never edits files itself."""
    if decision.mode == "opt":
        return (
            "Opt: workspace work belongs in the research project. "
            "This command will not edit method code or private notes. "
            "Use the coding agent for approved file changes."
        )
    return (
        "Mat: explain, derive, and compute. "
        "This command does not modify the researcher's files."
    )
