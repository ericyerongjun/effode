"""Exchange BFCL V4 simple_python files with the separately operated evaluator."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .data import _json_lines, read_records
from .experiment import Task, _completed_predictions, _new_file, _write
from .reporting import Measurement

REVISION = "f7cf7359b7ac615a0b294831c5ba2bc95ee4a000"
_IDS = tuple(f"simple_python_{i}" for i in range(400))


def _native(path: str | Path) -> Iterator[dict[str, Any]]:
    # Upstream uses a .json extension for line-delimited records.
    with Path(path).open(encoding="utf-8-sig") as stream:
        yield from _json_lines(stream, str(path))


def _index(rows: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    records = {}
    for row in rows:
        key = row.get("id")
        if not isinstance(key, str) or key not in _IDS or key in records:
            raise ValueError(f"Unknown or duplicate BFCL simple_python ID {key!r}")
        records[key] = row
    return records


def _complete(rows: Iterable[dict[str, Any]]) -> Iterator[tuple[str, dict[str, Any]]]:
    records = _index(rows)
    if len(records) != len(_IDS):
        raise ValueError(
            f"Expected all {len(_IDS)} simple_python IDs, found {len(records)}"
        )
    for key in _IDS:
        yield key, records[key]


def simple_python(path: str | Path) -> Iterator[Task]:
    """Read the upstream question file. The external grader owns the references."""
    for key, row in _complete(_native(path)):
        if "question" not in row or "function" not in row:
            raise ValueError(f"Expected question and function for {key!r}")
        yield Task(key, {"question": row["question"], "function": row["function"]})


def export_simple_python(predictions: str | Path, *, output: str | Path) -> Path:
    """Preserve the model handler's native result value, including decode failures."""
    source = _completed_predictions(predictions)
    path = Path(output)
    with _new_file(path, suffix=".json") as stream:
        for key, row in _complete(read_records(source)):
            if "prediction" not in row:
                raise ValueError(f"Missing prediction for {key!r}")
            _write(stream, id=key, result=row["prediction"])
    return path


@dataclass(frozen=True, slots=True)
class CategoryScore:
    """One imported category measurement and the outcomes used for comparisons."""

    measurement: Measurement
    outcomes: dict[str, bool]


def read_simple_python_score(path: str | Path, *, label: str) -> CategoryScore:
    """Read a complete upstream score file. This does not run or authenticate a grader."""
    rows = _native(path)
    header = next(rows, {})
    failures = _index(rows)
    if len({row.get("model_name") for row in failures.values()}) > 1:
        raise ValueError("BFCL failure records mix different model handlers")
    if any(
        row.get("test_category") != "simple_python" or row.get("valid") is not False
        for row in failures.values()
    ):
        raise ValueError("Expected only simple_python failures after the score header")
    total = len(_IDS)
    correct = total - len(failures)
    if (
        header.get("total_count") != total
        or header.get("correct_count") != correct
        or header.get("accuracy") != correct / total
    ):
        raise ValueError(
            "BFCL score header disagrees with the full category failure records"
        )
    return CategoryScore(
        Measurement(label, correct / total), {key: key not in failures for key in _IDS}
    )
