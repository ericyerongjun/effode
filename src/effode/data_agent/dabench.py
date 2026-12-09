"""Local InfiAgent-DABench development tasks and full-denominator question scoring."""

import re
import shutil
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from urllib.parse import quote
from urllib.request import urlopen

from ..data import read_records
from ..experiment import Task
from ..storage import Storage

REVISION = "b455d578e30fee513abd79936cbdf7a6de026cb5"
SOURCE = f"infiagent/DABench@{REVISION} (dev)"
SCORER_REVISION = "3d6c4a70198e0a41fadf539f5b43c88b8c1a2d9c"


def _index(path: Path) -> dict[int, dict[str, Any]]:
    rows = {}
    for row in read_records(path):
        key = row.get("id")
        if type(key) is not int or key in rows:
            raise ValueError(f"{path} requires unique integer IDs, got {key!r}")
        rows[key] = row
    return rows


def _download(base: Path, relative: Path) -> None:
    url = f"https://huggingface.co/datasets/infiagent/DABench/resolve/{REVISION}/"
    destination = base / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    with (
        urlopen(url + quote(relative.as_posix()), timeout=60) as response,
        destination.open("xb") as stream,
    ):
        shutil.copyfileobj(response, stream)


def _select(
    base: Path,
    level: str | None,
    concept: str | None,
    table: str | None,
    *,
    download: bool,
) -> Iterator[Task]:
    questions = _index(base / "da-dev-questions.jsonl")
    labels = _index(base / "da-dev-labels.jsonl")
    if questions.keys() != labels.keys():
        raise ValueError("DABench questions and labels must cover the same IDs")

    for key, row in questions.items():
        name = row["file_name"]
        if level is not None and row["level"] != level:
            continue
        if concept is not None and concept not in row["concepts"]:
            continue
        if table is not None and name != table:
            continue
        if Path(name).name != name or not name.endswith(".csv"):
            raise ValueError(f"Invalid DABench table name for question {key}: {name!r}")
        relative = Path("da-dev-tables") / name
        if not (base / relative).is_file():
            if not download:
                raise FileNotFoundError(f"Question {key} needs {base / relative}")
            _download(base, relative)
        visible = {
            "question": row["question"],
            "constraints": row["constraints"],
            "format": row["format"],
            "files": {name: relative.as_posix()},
        }
        yield Task(str(key), visible, labels[key])


def tasks(
    root: str | Path,
    *,
    level: str | None = None,
    concept: str | None = None,
    table: str | None = None,
) -> Iterator[Task]:
    """Join local dev questions and labels by ID. Only selected CSVs are required.

    Filters intersect and match the original spelling. Each input declares its
    table relative to root. The unmodified label record stays in the reference.
    """
    return _select(Path(root).expanduser(), level, concept, table, download=False)


@contextmanager
def temporary(
    *,
    level: str | None = None,
    concept: str | None = None,
    table: str | None = None,
    limit: int | None = None,
    storage: Storage | None = None,
) -> Iterator[tuple[Path, list[Task]]]:
    """Fetch selected dev tables for this context only, without a shared Hub cache."""
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive")
    storage = storage or Storage.from_config()
    scratch = storage.tmp.resolve()
    if storage.datasets_read_only and scratch.is_relative_to(
        storage.datasets.resolve()
    ):
        raise ValueError("Choose scratch storage outside the read-only dataset root")
    scratch.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="dabench-", dir=scratch) as tmp:
        root = Path(tmp)
        for filename in ("da-dev-questions.jsonl", "da-dev-labels.jsonl"):
            _download(root, Path(filename))
        selected = _select(root, level, concept, table, download=True)
        batch = list(islice(selected, limit))
        if not batch:
            raise ValueError("No DABench questions matched the selection")
        yield root, batch


def _matches(value: str, expected: str) -> bool:
    if value == expected:
        return True
    try:
        return abs(float(value) - float(expected)) < 1e-6
    except ValueError:
        return False


def question_correct(prediction: str, reference: Mapping[str, Any]) -> bool:
    """Score raw @name[value] text locally, counting empty responses as incorrect.

    As in the pinned evaluator, the last occurrence of a name wins on both
    sides. Extra predictions are ignored. No model reformats the response.
    """
    if not isinstance(prediction, str):
        raise ValueError("DABench predictions must be text")
    if not isinstance(reference, Mapping) or "common_answers" not in reference:
        raise ValueError("DABench scoring needs a reference with common_answers")
    expected = dict(reference["common_answers"])
    if not expected:
        raise ValueError("DABench requires a nonempty answer key")
    supplied = dict(re.findall(r"@(\w+)\[(.*?)\]", prediction))
    return all(
        name in supplied and _matches(supplied[name], value)
        for name, value in expected.items()
    )
