"""Discover research resources offline and retrieve selected public files on demand."""

from __future__ import annotations

import json
import tempfile
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import asdict, dataclass
from importlib import import_module
from pathlib import Path
from typing import Any

from ._baselines import BASELINES
from ._catalog_entry import Entry as Entry
from ._datasets import DATASETS
from ._remote import RemoteFile, download, inventory
from .storage import Storage

_ENTRIES = sorted((*DATASETS, *BASELINES), key=lambda item: (item.kind, item.id))
_RECEIPT = ".effode-source.json"

# Upstream work on the named workload. Check the specific protocol before comparing.
_BASELINES_BY_DATASET = {
    "bird": ("chess", "din-sql", "dail-sql"),
    "blade": ("blade-agents",),
    "da-code": ("da-code-agent",),
    "dabench": ("infiagent", "metagpt-di", "jupiter"),
    "dataagentbench": ("dataagentbench-scaffold",),
    "databench": ("databench-baseline",),
    "datascibench": ("datascibench-interpreter",),
    "dca-bench": ("dca-curator",),
    "discoverybench": ("discoverybench-agents",),
    "mle-bench": ("mle-bench-agents",),
    "osworld": ("agentlab",),
    "scienceagentbench": ("scienceagentbench-agent",),
    "spider": ("din-sql", "dail-sql"),
    "spider2": ("spider-agent",),
    "spreadsheetbench": ("spreadsheetbench-agent",),
    "swe-bench-verified": ("mini-swe-agent",),
    "webarena": ("agentlab",),
}


def related(resource_id: str) -> tuple[str, ...]:
    """Return linked upstream baseline IDs for a dataset, or datasets for a baseline."""
    if get(resource_id).kind == "dataset":
        return _BASELINES_BY_DATASET.get(resource_id, ())
    return tuple(
        key for key, ids in _BASELINES_BY_DATASET.items() if resource_id in ids
    )


def list_entries(
    *,
    kind: str | None = None,
    topic: str | None = None,
    related_to: str | None = None,
    search: str = "",
    downloadable: bool = False,
) -> list[Entry]:
    """Search the installed index. Every whitespace-separated search term must match."""
    matches = []
    linked = related(related_to) if related_to else None
    for entry in _ENTRIES:
        if linked is not None and entry.id not in linked:
            continue
        if kind and entry.kind != kind:
            continue
        if topic and topic.casefold() not in (tag.casefold() for tag in entry.topics):
            continue
        if downloadable and not entry.provider:
            continue
        text = " ".join(
            (
                entry.id,
                entry.name,
                *entry.topics,
                *related(entry.id),
                entry.description,
                entry.notes,
                entry.url,
            )
        ).casefold()
        if all(word in text for word in search.casefold().split()):
            matches.append(entry)
    return matches


def get(resource_id: str) -> Entry:
    """Look up a stable catalog ID without contacting upstream."""
    for entry in _ENTRIES:
        if entry.id == resource_id:
            return entry
    raise ValueError(f"Unknown resource {resource_id!r}. Use effode catalog list.")


def describe(resource_id: str) -> dict[str, Any]:
    """Include the installation's adapter availability alongside upstream metadata."""
    entry = get(resource_id)
    installed = False
    if entry.adapter:
        module, name = entry.adapter.rsplit(".", 1)
        with suppress(ModuleNotFoundError):
            installed = callable(getattr(import_module(module), name, None))
    return {
        **asdict(entry),
        "downloadable": entry.provider is not None,
        "adapter_installed": installed,
        "related": related(resource_id),
    }


@dataclass(frozen=True, slots=True)
class Plan:
    """A selection at one upstream revision. Sizes exclude transfer overhead."""

    entry: Entry
    destination: Path
    files: tuple[RemoteFile, ...]
    paths: tuple[str, ...]

    @property
    def total_bytes(self) -> int | None:
        if any(item.size is None for item in self.files):
            return None
        return sum(item.size or 0 for item in self.files)

    def summary(self) -> dict[str, Any]:
        return {
            "id": self.entry.id,
            "kind": self.entry.kind,
            "url": self.entry.url,
            "revision": self.entry.revision,
            "destination": str(self.destination),
            "selection": self.paths or "all",
            "file_count": len(self.files),
            "total_bytes": self.total_bytes,
        }


def plan(
    resource_id: str,
    *,
    paths: Iterable[str] = (),
    suggested: bool = False,
    output: str | Path | None = None,
    storage: Storage | None = None,
) -> Plan:
    """List exact files or directory subtrees. With no selection, include the full source."""
    entry = get(resource_id)
    store = storage or Storage.from_config()
    if output is None:
        root = store.datasets if entry.kind == "dataset" else store.cache / "baselines"
        destination = root / entry.id / (entry.revision or "")
    else:
        destination = Path(output).expanduser().absolute()
    if isinstance(paths, str):
        paths = (paths,)
    selected = tuple(dict.fromkeys(p.rstrip("/") for p in paths))
    if suggested:
        if selected or not entry.paths:
            raise ValueError("Use suggested alone on an entry with suggested paths")
        selected = entry.paths
    files = inventory(entry)
    if selected:

        def matches(path: str, prefix: str) -> bool:
            return path == prefix or path.startswith(prefix + "/")

        for prefix in selected:
            if not any(matches(item.path, prefix) for item in files):
                raise ValueError(
                    f"No such file or directory in {resource_id}: {prefix!r}"
                )
        files = [item for item in files if any(matches(item.path, p) for p in selected)]
    if not files:
        raise ValueError(f"No files available in {resource_id}")
    return Plan(entry, destination, tuple(files), selected)


def _check_writable_root(path: Path, store: Storage) -> None:
    if not store.datasets_read_only:
        return
    resolved = path.resolve()
    datasets = store.datasets.resolve()
    # On case-insensitive volumes, differently spelled paths may identify one mount.
    if resolved.is_relative_to(datasets) or (
        datasets.exists()
        and any(
            p.exists() and p.samefile(datasets) for p in (resolved, *resolved.parents)
        )
    ):
        raise ValueError("Choose an output outside the read-only dataset root")


def _retrieve(selection: Plan, store: Storage, max_bytes: int | None) -> Path:
    destination = selection.destination
    _check_writable_root(destination, store)
    if destination.exists():
        raise FileExistsError(f"Choose a new output directory: {destination}")
    for item in selection.files:
        parts = item.path.split("/")
        if (
            any(part.casefold() in {"", ".", "..", ".git", _RECEIPT} for part in parts)
            or "\\" in item.path
            or ":" in item.path
        ):
            raise ValueError(f"Unsupported upstream path {item.path!r}")
        if item.unsupported or item.size is None:
            raise ValueError(
                f"Cannot fetch {item.path} ({item.unsupported or 'unknown size'}). Select regular files or use upstream access."
            )
    size = selection.total_bytes
    if max_bytes is not None and (size is None or size > max_bytes):
        raise ValueError(
            f"Selection requires {size} bytes, exceeding the {max_bytes} byte limit"
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".effode-", dir=destination.parent
    ) as staging:
        stage = Path(staging)

        def copy(item: RemoteFile) -> None:
            download(selection.entry, item, stage / item.path)

        with ThreadPoolExecutor(max_workers=4) as pool:
            for _ in pool.map(copy, selection.files):
                pass
        children = list(stage.iterdir())
        receipt = {
            **selection.summary(),
            "files": [item.path for item in selection.files],
        }
        marker = stage / _RECEIPT
        marker.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        destination.mkdir(mode=0o700)
        moved = []
        try:
            for child in [*children, marker]:
                moved.append(child.rename(destination / child.name))
        except OSError:
            for child in moved:
                child.rename(stage / child.name)
            destination.rmdir()
            raise
    return destination


def fetch(
    resource_id: str,
    *,
    paths: Iterable[str] = (),
    suggested: bool = False,
    output: str | Path | None = None,
    storage: Storage | None = None,
    max_bytes: int | None = None,
) -> Path:
    """Save selected files in a new directory. Never install or execute downloaded code."""
    store = storage or Storage.from_config()
    selection = plan(
        resource_id, paths=paths, suggested=suggested, output=output, storage=store
    )
    return _retrieve(selection, store, max_bytes)


@contextmanager
def temporary(
    resource_id: str,
    *,
    paths: Iterable[str] = (),
    suggested: bool = False,
    storage: Storage | None = None,
    max_bytes: int | None = None,
) -> Iterator[Path]:
    """Keep a selection only for the lifetime of this context."""
    store = storage or Storage.from_config()
    _check_writable_root(store.tmp, store)
    store.tmp.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="catalog-", dir=store.tmp) as scratch:
        yield fetch(
            resource_id,
            paths=paths,
            suggested=suggested,
            output=Path(scratch) / resource_id,
            storage=store,
            max_bytes=max_bytes,
        )
