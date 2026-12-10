"""Resolve storage settings without creating directories or changing process state."""

from __future__ import annotations

import os
import re
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Self

_Path = str | os.PathLike[str]
_DIRECTORIES = ("datasets", "cache", "results", "intermediates", "tmp")
_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z_0-9]*)\}")


def _path(value: _Path, base: Path, source: str) -> Path:
    raw = os.fspath(value)

    def expand(match: re.Match[str]) -> str:
        name = match.group(1)
        result = os.environ.get(name)
        if not result:
            raise ValueError(
                f"{source} requires a nonempty environment variable {name}"
            )
        return result

    if not raw.strip() or "\x00" in raw or "${" in _VARIABLE.sub("", raw):
        raise ValueError(f"{source} must contain a valid nonempty path")
    try:
        path = Path(_VARIABLE.sub(expand, raw)).expanduser()
    except RuntimeError as exc:
        raise ValueError(f"Cannot expand the home directory for {source}") from exc
    try:
        return (base / path).resolve()
    except RuntimeError as exc:
        # Before Python 3.13, Path.resolve reports symlink loops this way.
        raise ValueError(f"Cannot resolve the directory for {source}") from exc


def _user_base(kind: str) -> Path:
    # The XDG specification requires ignoring relative base directories.
    xdg = Path(os.environ.get(f"XDG_{kind.upper()}_HOME", ""))
    if xdg.is_absolute():
        return xdg
    home = Path.home()
    if sys.platform == "darwin":
        return (
            home / "Library" / ("Caches" if kind == "cache" else "Application Support")
        )
    if sys.platform == "win32":
        local = Path(os.environ.get("LOCALAPPDATA", ""))
        return local if local.is_absolute() else home / "AppData" / "Local"
    return home / {"config": ".config", "cache": ".cache", "data": ".local/share"}[kind]


def _default(name: str) -> Path:
    if name != "tmp":
        kind = "data" if name in ("datasets", "results") else "cache"
        return (_user_base(kind) / "effode" / name).resolve()

    # tempfile.gettempdir() probes by writing files and caches a process-wide choice.
    # Workers must create private, unique workspaces beneath this proposed root.
    base = next(
        (os.environ[k] for k in ("TMPDIR", "TEMP", "TMP") if os.environ.get(k)), ""
    )
    if os.name == "nt":
        parent = Path(base) if base else _user_base("cache") / "Temp"
        return (parent / "effode").resolve()
    return (Path(base or "/tmp") / f"effode-{os.getuid()}").resolve()


def _profile(
    config: _Path | None, cwd: Path
) -> tuple[Path, dict[str, str], bool | None]:
    explicit = config is not None or "EFFODE_CONFIG" in os.environ
    if explicit:
        path = _path(
            config if config is not None else os.environ["EFFODE_CONFIG"], cwd, "config"
        )
    else:
        path = (_user_base("config") / "effode" / "config.toml").resolve()
    try:
        with path.open("rb") as stream:
            doc = tomllib.load(stream)
    except FileNotFoundError:
        if explicit:
            raise
        return path, {}, None
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"Invalid TOML in {path}: {exc}") from exc

    unknown_sections = sorted(doc.keys() - {"paths", "storage"})
    if unknown_sections:
        raise ValueError(f"{path}: unknown top-level setting {unknown_sections[0]!r}")
    paths = doc.get("paths", {})
    storage = doc.get("storage", {})
    for section, table, allowed in (
        ("paths", paths, {*_DIRECTORIES, "home"}),
        ("storage", storage, {"datasets_read_only"}),
    ):
        if not isinstance(table, dict):
            raise ValueError(f"{path}: [{section}] must be a table")
        unknown = sorted(table.keys() - allowed)
        if unknown:
            raise ValueError(f"{path}: unknown [{section}] setting {unknown[0]}")
    for key, value in paths.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{path}: paths.{key} must be a nonempty string")
    readonly = storage.get("datasets_read_only")
    if readonly is not None and not isinstance(readonly, bool):
        raise ValueError(f"{path}: storage.datasets_read_only must be a boolean")
    return path, paths, readonly


def _read_only(
    argument: bool | None, configured: bool | None, profile: Path
) -> tuple[bool, str]:
    if argument is not None:
        if not isinstance(argument, bool):
            raise ValueError("datasets_read_only must be a boolean")
        return argument, "argument:datasets_read_only"
    key = "EFFODE_DATASETS_READ_ONLY"
    if key in os.environ:
        value = os.environ[key].strip().lower()
        if value not in {"true", "false", "1", "0"}:
            raise ValueError(f"{key} must be true, false, 1, or 0")
        return value in {"true", "1"}, f"env:{key}"
    if configured is not None:
        return configured, f"config:{profile}#storage.datasets_read_only"
    return False, "default"


@dataclass(frozen=True, slots=True)
class Storage:
    """Resolved absolute roots and the requested dataset access policy.

    Construct with :meth:`from_config`. Resolution never tests writability or
    creates paths. Code opening a dataset must honor the read-only flag.
    """

    datasets: Path
    cache: Path
    results: Path
    intermediates: Path
    tmp: Path
    datasets_read_only: bool
    _sources: tuple[tuple[str, str], ...] = field(compare=False, repr=False)

    @property
    def sources(self) -> Mapping[str, str]:
        """Read-only provenance for all settings, without storing environment values."""
        return MappingProxyType(dict(self._sources))

    @classmethod
    def from_config(
        cls,
        config: _Path | None = None,
        *,
        home: _Path | None = None,
        datasets: _Path | None = None,
        cache: _Path | None = None,
        results: _Path | None = None,
        intermediates: _Path | None = None,
        tmp: _Path | None = None,
        datasets_read_only: bool | None = None,
    ) -> Self:
        """Resolve arguments, environment, TOML, then platform defaults.

        At each level a directory overrides that level's common home. Relative
        TOML values use the profile directory. Other relative paths use the
        caller's current directory. Paths accept tilde and ``${VAR}`` expansion.
        """
        cwd = Path.cwd()
        profile, paths, configured_readonly = _profile(config, cwd)
        sources: dict[str, str] = {}

        def resolve(name: str, argument: _Path | None) -> Path:
            key = f"EFFODE_{name.upper()}_DIR"
            choices = (
                (argument, cwd, f"argument:{name}", False),
                (home, cwd, "argument:home", True),
                (os.environ.get(key), cwd, f"env:{key}", False),
                (os.environ.get("EFFODE_HOME"), cwd, "env:EFFODE_HOME", True),
                (
                    paths.get(name),
                    profile.parent,
                    f"config:{profile}#paths.{name}",
                    False,
                ),
                (
                    paths.get("home"),
                    profile.parent,
                    f"config:{profile}#paths.home",
                    True,
                ),
            )
            for value, base, source, common in choices:
                if value is not None:
                    sources[name] = source
                    root = _path(value, base, source)
                    return (root / name).resolve() if common else root
            sources[name] = "default"
            return _default(name)

        readonly, origin = _read_only(datasets_read_only, configured_readonly, profile)
        return cls(
            datasets=resolve("datasets", datasets),
            cache=resolve("cache", cache),
            results=resolve("results", results),
            intermediates=resolve("intermediates", intermediates),
            tmp=resolve("tmp", tmp),
            datasets_read_only=readonly,
            _sources=(*sources.items(), ("datasets_read_only", origin)),
        )


def _check_writable_root(path: Path, store: Storage) -> None:
    if store.datasets_read_only:
        _check_outside_datasets(path, store.datasets)


def _check_outside_datasets(path: Path, datasets: Path) -> None:
    resolved = path.resolve()
    datasets = datasets.resolve()
    # On case-insensitive volumes, differently spelled paths may identify one mount.
    if resolved.is_relative_to(datasets) or (
        datasets.exists()
        and any(
            p.exists() and p.samefile(datasets) for p in (resolved, *resolved.parents)
        )
    ):
        raise ValueError("Choose an output outside the read-only dataset root")
