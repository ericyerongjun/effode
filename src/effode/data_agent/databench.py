"""SemEval DataBench tasks backed by local full or Lite Parquet tables."""

import re
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from functools import cache
from importlib import import_module
from pathlib import Path
from typing import Any

from ..experiment import Task

REVISION = "e75d53add267d2f9cfa32efd65ad77f0807adfad"
SOURCE = f"cardiffnlp/databench@{REVISION} (semeval)"


def tasks(
    root: str | Path,
    records: Iterable[Mapping[str, Any]],
    *,
    split: str,
    lite: bool = False,
    table: str | None = None,
    answer_type: str | None = None,
) -> Iterator[Task]:
    """Read native QA rows in source order. Supply the root containing data/.

    IDs include the split, variant, dataset and zero-based position within that
    table before filtering. Preserve the original order within each table.
    Only the chosen table files need to exist locally.
    """
    if split not in {"train", "dev", "test"}:
        raise ValueError("Choose the SemEval train, dev, or test split")
    base = Path(root).expanduser()
    variant, filename, target = (
        ("lite", "sample.parquet", "sample_answer")
        if lite
        else ("full", "all.parquet", "answer")
    )
    positions: Counter[str] = Counter()
    for row in records:
        name = row["dataset"]
        if not isinstance(name, str) or not re.fullmatch(
            r"[0-9]{3}_[A-Za-z0-9_]+", name
        ):
            raise ValueError(f"Invalid DataBench dataset name {name!r}")
        index = positions[name]
        positions[name] += 1
        if table is not None and name != table:
            continue
        if answer_type is not None and row["type"] != answer_type:
            continue
        relative = Path("data") / name / filename
        if not (base / relative).is_file():
            raise FileNotFoundError(f"DataBench {variant} needs {base / relative}")
        yield Task(
            f"databench:{split}:{variant}:{name}:{index}",
            {
                "question": row["question"],
                "files": {"table.parquet": relative.as_posix()},
            },
            {"answer": row[target], "type": row["type"]},
        )


@cache
def _evaluator() -> Any:
    try:
        module = import_module("databench_eval")
    except ModuleNotFoundError as exc:
        if exc.name != "databench_eval":
            raise
        raise ValueError("Install effode[databench] for DataBench scoring") from exc
    # Supplying QA prevents an implicit download of the entire question set.
    return module.Evaluator(qa={})


def question_correct(prediction: str, reference: Mapping[str, Any]) -> bool:
    """Delegate one answer to the optional upstream DataBench comparator."""
    if not isinstance(reference, Mapping) or "answer" not in reference:
        raise ValueError("DataBench scoring requires a reference with answer and type")
    semantic = reference.get("type")
    if not isinstance(semantic, str) or semantic.strip() not in {
        "boolean",
        "number",
        "category",
        "list[number]",
        "list[category]",
    }:
        raise ValueError("DataBench scoring requires a supported reference type")
    return bool(_evaluator().compare(prediction, reference["answer"], semantic))
