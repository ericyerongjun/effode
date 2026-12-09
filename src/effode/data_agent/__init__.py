"""Bind portable table references to a lab's local files for one task at a time."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from ..experiment import Task, run
from ..storage import Storage
from . import dabench

Analysis = Callable[[dict[str, Any], dict[str, Path], Path], Any]


def with_workspace(
    method: Analysis, *, root: str | Path | None = None, storage: Storage | None = None
) -> Callable[[dict[str, Any]], Any]:
    """Adapt method(request, files, scratch) for effode.run or effode.predict.

    Each input declares a files mapping from logical names to paths under root.
    The method gets the remaining fields, resolved original files, and a fresh
    temporary directory. Treat originals as read-only. This is for trusted code.
    """
    store = storage or Storage.from_config()
    base = (store.datasets if root is None else Path(root).expanduser()).resolve(
        strict=True
    )
    if store.datasets_read_only and store.tmp.resolve().is_relative_to(store.datasets):
        raise ValueError(
            "Choose scratch storage outside the read-only dataset directory"
        )

    def invoke(payload: dict[str, Any]) -> Any:
        request = dict(payload)
        declared = request.pop("files", None)
        if not isinstance(declared, dict):
            raise ValueError(
                "Each task needs a files mapping of names to relative paths"
            )
        files = {}
        for name, relative in declared.items():
            if not isinstance(relative, str) or Path(relative).anchor:
                raise ValueError(f"Expected a relative file path for {name!r}")
            path = (base / relative).resolve(strict=True)
            if not path.is_relative_to(base) or not path.is_file():
                raise ValueError(f"Expected a file under the dataset root for {name!r}")
            files[name] = path
        store.tmp.mkdir(mode=0o700, parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="task-", dir=store.tmp) as scratch:
            return method(request, files, Path(scratch))

    return invoke


def run_dabench(
    method: Analysis,
    *,
    root: str | Path | None = None,
    level: str | None = None,
    concept: str | None = None,
    table: str | None = None,
    limit: int | None = None,
    output: str | Path | None = None,
    storage: Storage | None = None,
) -> Path:
    """Run a local selection, or temporarily fetch the pinned development files.

    Return the durable task and prediction directory. Omit root to download
    only selected tables and remove the downloads on exit. Local files stay put.
    """
    store = storage or Storage.from_config()
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive")
    selection = (
        f"level={level!r}, concept={concept!r}, table={table!r}, limit={limit!r}"
    )

    def execute(base: str | Path, tasks: Iterable[Task], source: str) -> Path:
        return run(
            tasks,
            with_workspace(method, root=base, storage=store),
            output=output,
            storage=store,
            source=f"{source}, {selection}",
        )

    if root is not None:
        tasks = dabench.tasks(root, level=level, concept=concept, table=table)
        return execute(root, islice(tasks, limit), "Local InfiAgent-DABench dev")
    with dabench.temporary(
        level=level, concept=concept, table=table, limit=limit, storage=store
    ) as (base, selected):
        return execute(base, selected, dabench.SOURCE)
