"""Structure a research discussion without taking ownership of the method."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import _deepseek
from .intent import IntentDecision, Mode, decide, mode_note

_NOTES_LIMIT = 64 * 1024
_PROMPT = (
    "You help a researcher brainstorm a method, experiment, or paper question. "
    "Keep their method and private notes in their project. Do not invent "
    "measurements or claim results. Return JSON only with keys hypotheses, "
    "controls, missing_choices, next_steps, and discussion. Each list holds "
    "short strings. discussion is a short paragraph."
)


def brainstorm(
    question: str,
    *,
    mode: str | None = "auto",
    notes: str | None = None,
    previous: str | None = None,
    offline: bool = False,
) -> dict[str, Any]:
    """Return a local brainstorm, and call the model only when a key is set."""
    question = (question or "").strip()
    if not question:
        raise ValueError("Supply a research question")
    previous_mode: Mode | None
    if previous == "mat":
        previous_mode = "mat"
    elif previous == "opt":
        previous_mode = "opt"
    else:
        previous_mode = None
    decision = decide(mode, question, previous=previous_mode)
    note_text = _read_notes(notes)
    result: dict[str, Any] = {
        "question": question,
        "mode": decision.as_dict(),
        "guidance": mode_note(decision),
        **_local_plan(question, decision, note_text),
        "model": {"status": "skipped", "detail": "offline brainstorm"},
    }
    if offline:
        return result
    if _deepseek.api_key() is None:
        result["model"] = _deepseek.unavailable()
        return result
    result["model"] = _model_discuss(question, decision, note_text, result)
    return result


def _local_plan(
    question: str, decision: IntentDecision, notes: str | None
) -> dict[str, Any]:
    hypotheses = [
        f"The proposed change in “{question}” alters the agreed success measure.",
        "A control that keeps the same tasks, budget, and metric leaves the measure unchanged.",
    ]
    controls = [
        "Keep the task selection, metric, denominator, and budget fixed.",
        "Change one factor at a time and retain failed trials.",
    ]
    missing_choices = [
        "What observation would change the researcher's conclusion?",
        "Which dataset or workload, split, metric, and success threshold apply?",
        "What stays under the researcher's direct control?",
    ]
    next_steps = [
        "Agree on the protocol before examining results.",
        "Use effode verify for any closed-form or numeric claim.",
        "Keep method code and private notes in the research project.",
    ]
    discussion = (
        "This is a planning scaffold, not a result. "
        "Fill the missing choices with the researcher before running work."
    )
    plan: dict[str, Any] = {
        "hypotheses": hypotheses,
        "controls": controls,
        "missing_choices": missing_choices,
        "next_steps": next_steps,
        "discussion": discussion,
    }
    if notes:
        plan["notes_used"] = True
        plan["discussion"] = (
            discussion + " Private notes were read from the research project."
        )
    if decision.mode == "opt":
        next_steps.append(
            "Make any approved file changes in the research project, not in effode."
        )
    return plan


def _read_notes(path: str | None) -> str | None:
    if path is None:
        return None
    file = Path(path)
    if not file.is_file():
        raise ValueError(f"Notes file not found: {path}")
    data = file.read_bytes()
    if len(data) > _NOTES_LIMIT:
        raise ValueError("Notes file is larger than 64 KiB")
    return data.decode("utf-8")


def _model_discuss(
    question: str,
    decision: IntentDecision,
    notes: str | None,
    local: dict[str, Any],
) -> dict[str, Any]:
    payload = {
        "question": question,
        "mode": decision.as_dict(),
        "notes": notes,
        "local": {
            key: local[key]
            for key in (
                "hypotheses",
                "controls",
                "missing_choices",
                "next_steps",
                "discussion",
            )
        },
    }
    raw = _deepseek.complete(
        [
            {"role": "system", "content": _PROMPT},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
        ]
    )
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {"status": "received", "detail": raw}
    if not isinstance(parsed, dict):
        return {"status": "received", "detail": raw}
    return {"status": "received", "detail": parsed}
