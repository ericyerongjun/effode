"""Read records in source order without requiring a dataset framework."""

from __future__ import annotations

import csv
import json
import os
from collections.abc import Generator, Iterator
from contextlib import ExitStack
from importlib import import_module
from io import TextIOWrapper
from pathlib import Path
from typing import Any, TextIO
from zipfile import ZipFile

from .storage import Storage


def _csv(stream: TextIO, source: str) -> Iterator[dict[str, Any]]:
    reader = csv.reader(stream, strict=True)
    try:
        header = next(reader, [])
        if not header or not all(header) or len(set(header)) != len(header):
            raise ValueError(f"{source} needs a CSV header with unique, nonempty names")
        for fields in reader:
            if not fields:
                continue
            if len(fields) != len(header):
                raise ValueError(f"{source}:{reader.line_num}: wrong CSV field count")
            yield dict(zip(header, fields, strict=True))
    except csv.Error as exc:
        raise ValueError(f"{source}:{reader.line_num}: {exc}") from exc


def _json_lines(stream: TextIO, source: str) -> Iterator[dict[str, Any]]:
    for line_number, line in enumerate(stream, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{source}:{line_number}: {exc.msg}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"{source}:{line_number}: expected a JSON object")
        yield row


def read_records(
    path: str | os.PathLike[str], *, member: str | None = None
) -> Generator[dict[str, Any]]:
    """Stream UTF-8 JSONL or CSV, or load a JSON array. ZIP members need no extraction."""
    path = Path(path)
    source = str(path)
    with ExitStack() as stack:
        if path.suffix.lower() == ".zip":
            if not member:
                raise ValueError(f"Specify member for ZIP archive {path}")
            archive = stack.enter_context(ZipFile(path))
            if archive.namelist().count(member) != 1:
                raise ValueError(
                    f"{path} must contain exactly one member named {member!r}"
                )
            raw = stack.enter_context(archive.open(member))
            source = f"{path}!{member}"
        else:
            if member is not None:
                raise ValueError("member applies only to ZIP archives")
            raw = stack.enter_context(path.open("rb"))
        stream = stack.enter_context(
            TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        )
        suffix = Path(member or path).suffix.lower()
        if suffix == ".csv":
            yield from _csv(stream, source)
        elif suffix in {".jsonl", ".ndjson"}:
            yield from _json_lines(stream, source)
        elif suffix == ".json":
            rows = json.load(stream)
            if not isinstance(rows, list):
                raise ValueError(f"{source}: expected a JSON array")
            for index, row in enumerate(rows):
                if not isinstance(row, dict):
                    raise ValueError(f"{source}[{index}]: expected a JSON object")
                yield row
        else:
            raise ValueError(f"Expected JSONL, NDJSON, JSON or CSV at {source}")


def read_huggingface(
    repo_id: str,
    *,
    split: str,
    revision: str,
    config: str | None = None,
    storage: Storage | None = None,
) -> Generator[dict[str, Any]]:
    """Stream one named Hub split. Use a commit revision for repeatable selection."""
    if not split or not revision:
        raise ValueError("Specify both a split and a revision")
    if Path(repo_id).exists():
        raise ValueError(f"Local path {repo_id!r} shadows the requested Hub dataset")
    try:
        datasets = import_module("datasets")
    except ModuleNotFoundError as exc:
        if exc.name != "datasets":
            raise
        raise ValueError(
            "Install effode[huggingface] to read Hugging Face datasets"
        ) from exc
    storage = storage or Storage.from_config()
    cache = (storage.cache / "huggingface" / "datasets").resolve()
    if storage.datasets_read_only and cache.is_relative_to(storage.datasets):
        raise ValueError("Move the cache outside the read-only dataset directory")
    yield from datasets.load_dataset(
        repo_id,
        name=config,
        split=split,
        revision=revision,
        cache_dir=str(cache),
        streaming=True,
    )
