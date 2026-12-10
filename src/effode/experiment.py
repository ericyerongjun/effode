"""Prepare tasks once, run a method, and score saved predictions independently."""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any, TextIO

from .data import read_records
from .evaluation import _validate_id
from .reporting import Measurement
from .storage import Storage

Method = Callable[[Any], Any] | Sequence[str]
Scorer = Callable[[Any, Any], float]


@dataclass(frozen=True, slots=True)
class Task:
    """One stable ID, the JSON input visible to a method, and a private target."""

    id: str
    input: Any
    reference: Any = None


def _write(stream: TextIO, **row: Any) -> None:
    stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def prepare(
    tasks: Iterable[Task],
    *,
    output: str | Path | None = None,
    source: str | None = None,
    storage: Storage | None = None,
) -> Path:
    """Save the selected population once. Only inputs.jsonl goes to the method."""
    storage = storage or Storage.from_config()
    root = storage.results if output is None else Path(output).expanduser().absolute()
    if storage.datasets_read_only and root.resolve().is_relative_to(storage.datasets):
        raise ValueError(
            "Choose a results directory outside the read-only dataset root"
        )
    if output is None:
        root.mkdir(parents=True, exist_ok=True)
        directory = Path(tempfile.mkdtemp(prefix="run-", dir=root))
    else:
        directory = root
        directory.mkdir(mode=0o700, parents=True)

    ids: set[str] = set()
    with (
        (directory / "inputs.jsonl").open("x", encoding="utf-8") as inputs,
        (directory / "references.jsonl").open("x", encoding="utf-8") as references,
    ):
        for task in tasks:
            _validate_id(task.id, "Task")
            if task.id in ids:
                raise ValueError(f"Duplicate task ID {task.id!r}")
            ids.add(task.id)
            _write(inputs, id=task.id, input=task.input)
            _write(references, id=task.id, reference=task.reference)
    if not ids:
        raise ValueError("Select at least one task")
    with (directory / "tasks.json").open("x", encoding="utf-8") as manifest:
        _write(
            manifest,
            schema_version=1,
            count=len(ids),
            source=source,
            effode=version("effode"),
        )
    return directory


def _count(directory: Path) -> int:
    manifest = json.loads((directory / "tasks.json").read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1 or not manifest.get("count"):
        raise ValueError("Expected a completed version 1 task selection")
    return int(manifest["count"])


def _rows(path: Path, field: str) -> Iterator[tuple[str, Any]]:
    for position, row in enumerate(read_records(path), 1):
        if "id" not in row or field not in row:
            raise ValueError(f"{path}, record {position} needs id and {field}")
        _validate_id(row["id"], str(path))
        yield row["id"], row[field]


def _completed_predictions(path: str | Path) -> Path:
    path = Path(path)
    if path.name.endswith(".partial.jsonl"):
        raise ValueError("An unfinished prediction file cannot be scored or exported")
    return path


@contextmanager
def _new_file(path: Path, *, suffix: str = ".jsonl") -> Iterator[TextIO]:
    """Keep interrupted output visible without publishing it as a finished result."""
    if path.suffix != suffix or path.name.endswith(".partial" + suffix):
        raise ValueError(
            f"Choose a {suffix} output file without the reserved .partial suffix"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial" + suffix)
    if path.exists():
        raise FileExistsError(f"Choose a new output file: {path}")
    with partial.open("x", encoding="utf-8") as stream:
        yield stream
    # Publish without replacing a file created while a long method was running.
    path.hardlink_to(partial)
    partial.unlink()


def _paired(
    expected: Iterable[tuple[str, Any]], predictions: Path, count: int
) -> Iterator[tuple[str, Any, Any]]:
    # Buffer only predictions that arrived ahead of the requested task.
    pending: dict[str, Any] = {}
    seen: set[str] = set()
    rows = _rows(predictions, "prediction")
    for key, target in expected:
        if key in seen:
            raise ValueError(f"Duplicate task ID {key!r}")
        while key not in pending:
            record = next(rows, None)
            if record is None:
                raise ValueError(f"Missing prediction for {key!r}")
            task_id, prediction = record
            if task_id in seen or task_id in pending:
                raise ValueError(f"Duplicate prediction for {task_id!r}")
            pending[task_id] = prediction
        seen.add(key)
        yield key, pending.pop(key), target
    if pending or next(rows, None) is not None:
        raise ValueError("Unexpected or repeated prediction outside the selected tasks")
    if len(seen) != count:
        raise ValueError(f"Expected {count} tasks, found {len(seen)}")


def predict(
    directory: str | Path, method: Method, *, output: str | Path | None = None
) -> Path:
    """Apply a callable per input, or run one trusted JSONL command for the batch."""
    root = Path(directory)
    count = _count(root)
    inputs = root / "inputs.jsonl"
    path = Path(output) if output is not None else root / "predictions.jsonl"
    if not callable(method) and (isinstance(method, str) or not method):
        raise ValueError("Supply a command as a nonempty argument list")
    with _new_file(path) as stream:
        if callable(method):
            total = 0
            for key, value in _rows(inputs, "input"):
                _write(stream, id=key, prediction=method(value))
                total += 1
            if total != count:
                raise ValueError(f"Expected {count} inputs, found {total}")
        else:
            with inputs.open("rb") as stdin:
                status = subprocess.run(method, stdin=stdin, stdout=stream, check=False)
            if status.returncode:
                raise ValueError(
                    f"Method exited with status {status.returncode}. Partial output: {stream.name}"
                )
            for _ in _paired(_rows(inputs, "input"), Path(stream.name), count):
                pass
    return path


def run(
    tasks: Iterable[Task],
    method: Method,
    *,
    output: str | Path | None = None,
    source: str | None = None,
    storage: Storage | None = None,
) -> Path:
    """Prepare tasks and predict once. Return the directory for reuse or scoring."""
    directory = prepare(tasks, output=output, source=source, storage=storage)
    try:
        predict(directory, method)
    except Exception as exc:
        exc.add_note(f"Prepared tasks are available at {directory}")
        raise
    return directory


def exact_match(prediction: str, reference: str) -> bool:
    """Literal text equality. No normalization or benchmark-specific parsing."""
    if not isinstance(prediction, str) or not isinstance(reference, str):
        raise ValueError(
            "Text exact match needs strings. Supply a scorer for other data."
        )
    return prediction == reference


def _scorer(metric: str) -> Scorer:
    from .data_agent import dabench, databench

    scorers: dict[str, Scorer] = {
        "exact_match": exact_match,
        "dabench": dabench.question_correct,
        "databench": databench.question_correct,
    }
    return scorers[metric]


def evaluate(
    directory: str | Path,
    scorer: Scorer = exact_match,
    *,
    label: str,
    predictions: str | Path | None = None,
    scores: str | Path | None = None,
) -> Measurement:
    """Mean of one finite score per selected ID, ready for export_report."""
    root = Path(directory)
    count = _count(root)
    path = _completed_predictions(
        predictions if predictions is not None else root / "predictions.jsonl"
    )
    pairs = _paired(_rows(root / "references.jsonl", "reference"), path, count)

    def values(stream: TextIO | None) -> Iterator[float]:
        for key, prediction, reference in pairs:
            score = scorer(prediction, reference)
            if not isinstance(score, (float, int)) or not math.isfinite(score):
                raise ValueError(
                    f"Expected a finite numeric or boolean score for {key!r}"
                )
            if stream is not None:
                _write(stream, id=key, score=score)
            yield score

    with _new_file(Path(scores)) if scores is not None else nullcontext() as stream:
        return Measurement(label, math.fsum(values(stream)) / count)
