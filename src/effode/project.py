"""Named research projects with a private paper vault outside Git."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .storage import Storage, _check_writable_root

_Path = str | os.PathLike[str]
_NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


@dataclass(frozen=True)
class Project:
    """One research topic and the private directories that belong to it."""

    name: str
    root: Path
    vault: Path
    runs: Path
    record: Path

    def as_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "root": str(self.root),
            "vault": str(self.vault),
            "runs": str(self.runs),
            "record": str(self.record),
        }


def projects_root(
    *, config: _Path | None = None, storage: Storage | None = None
) -> Path:
    """Return the private projects directory without creating it."""
    home = os.environ.get("EFFODE_HOME")
    if home:
        return (Path(home).expanduser() / "projects").resolve()
    store = storage or Storage.from_config(config)
    return (store.results / "projects").resolve()


def init_project(
    name: str,
    root: _Path,
    *,
    config: _Path | None = None,
    storage: Storage | None = None,
) -> Project:
    """Create or reopen a project record and its vault. Does not edit the research tree."""
    clean = _clean_name(name)
    store = storage or Storage.from_config(config)
    folder = projects_root(config=config, storage=store) / clean
    _check_writable_root(folder, store)
    research = Path(root).expanduser().resolve()
    if not research.is_dir():
        raise ValueError(f"Research project directory does not exist: {research}")
    if (
        folder == research
        or folder.is_relative_to(research)
        or research.is_relative_to(folder)
    ):
        raise ValueError("Keep the project vault outside the research directory")
    folder.mkdir(parents=True, exist_ok=True)
    vault = folder / "papers"
    from .papers import Vault

    Vault.open(vault, storage=store)
    runs = folder / "runs"
    runs.mkdir(exist_ok=True)
    record = folder / "project.json"
    project = Project(clean, research, vault, runs, record)
    record.write_text(json.dumps(project.as_dict(), indent=2) + "\n", encoding="utf-8")
    return project


def load_project(
    name: str,
    *,
    config: _Path | None = None,
    storage: Storage | None = None,
) -> Project:
    """Read an existing project record. Missing projects raise ValueError."""
    clean = _clean_name(name)
    record = projects_root(config=config, storage=storage) / clean / "project.json"
    if not record.is_file():
        raise ValueError(f"No project named {clean}. Run effode project init first.")
    payload = json.loads(record.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Project record is not an object: {record}")
    runs = Path(str(payload["runs"])) if payload.get("runs") else record.parent / "runs"
    return Project(
        clean,
        Path(str(payload["root"])),
        Path(str(payload["vault"])),
        runs,
        record,
    )


def list_projects(
    *, config: _Path | None = None, storage: Storage | None = None
) -> list[Project]:
    """List project records under the private projects directory."""
    root = projects_root(config=config, storage=storage)
    if not root.is_dir():
        return []
    found: list[Project] = []
    for record in sorted(root.glob("*/project.json")):
        found.append(load_project(record.parent.name, config=config, storage=storage))
    return found


def list_runs(project: Project) -> list[dict[str, Any]]:
    """Return baseline run status for this project. Does not start a run."""
    from . import _batch

    if not project.runs.is_dir():
        return []
    found: list[dict[str, Any]] = []
    for folder in sorted(project.runs.iterdir()):
        if folder.name.startswith("baseline-") and (folder / "plan.json").is_file():
            status = _batch.status(folder)
            trials = status.get("trials") or []
            found.append(
                {
                    "directory": str(folder),
                    "state": status.get("state"),
                    "trials": [
                        {"label": row.get("label"), "state": row.get("state")}
                        for row in trials
                        if isinstance(row, dict)
                    ],
                }
            )
        elif folder.name.startswith("run-") and (folder / "tasks.json").is_file():
            state = (
                "predicted" if (folder / "predictions.jsonl").is_file() else "prepared"
            )
            found.append({"directory": str(folder), "state": state, "trials": []})
    return found


def _clean_name(name: str) -> str:
    clean = name.strip().lower()
    if not _NAME.fullmatch(clean):
        raise ValueError(
            "Project names use lowercase letters, digits, dots, underscores, or hyphens."
        )
    return clean


def project_payload(project: Project) -> dict[str, Any]:
    return project.as_dict()
