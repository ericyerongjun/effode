"""Inspect a baseline declaration without running or fetching its implementation."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from io import BufferedReader
from pathlib import Path, PurePosixPath
from typing import Any, cast

from jsonschema import Draft202012Validator

_MAX_RECIPE_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class RecipeInfo:
    """Declared identity, SHA-256 of the original recipe bytes, and files checked."""

    id: str
    version: str
    origin: str
    digest: str
    verified_files: int


@cache
def _validator() -> Draft202012Validator:
    schema = (
        files("effode")
        .joinpath("schemas")
        .joinpath("baseline-recipe.draft-1.schema.json")
    )
    return Draft202012Validator(json.loads(schema.read_text(encoding="utf-8")))


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _parse(raw: bytes) -> dict[str, Any]:
    if len(raw) > _MAX_RECIPE_BYTES:
        raise ValueError("Recipe exceeds the 4 MiB declaration limit")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
        # Reject non-finite numbers (including overflow) and lone surrogate escapes
        # anywhere in the document, including unconstrained method defaults.
        json.dumps(data, allow_nan=False, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"Invalid UTF-8 JSON recipe: {exc}") from exc

    error = next(_validator().iter_errors(data), None)
    if error is not None:
        field = error.json_path
        # Avoid echoing arbitrary input values, which may include private settings.
        if error.validator == "required":
            missing = sorted(set(error.validator_value) - error.instance.keys())
            raise ValueError(
                f"Missing required recipe fields at {field}: {', '.join(missing)}"
            )
        if field == "$.schema_version":
            raise ValueError("Unsupported recipe schema_version (expected draft-1)")
        raise ValueError(
            f"Invalid recipe field {field} (schema rule: {error.validator})"
        )
    return cast(dict[str, Any], data)


@contextmanager
def _regular_file(
    path: str | Path, parent: int | None = None
) -> Iterator[BufferedReader]:
    # Check before opening devices and again on the actual descriptor. Nonblocking
    # open avoids hanging if a FIFO replaces an ordinary file between the checks.
    info = os.stat(path, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular file without symlinks: {str(path)!r}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags, dir_fd=parent)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"Expected a regular file: {str(path)!r}")
        # A verified regular file can use blocking reads for hashlib.file_digest.
        if os.name == "posix":
            os.set_blocking(fd, True)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            yield stream
    finally:
        os.close(fd)


def _verify_file(root: int, item: dict[str, Any], field: str) -> None:
    location = item["location"]
    parts = PurePosixPath(location).parts
    if (
        not parts
        or location.startswith("/")
        or location.endswith("/")
        or ".." in parts
        or ":" in location
        or "\\" in location
        or "\x00" in location
    ):
        raise ValueError(
            f"{field}.location must name a local file under the recipe directory"
        )

    # Keep each directory descriptor pinned while opening the next component.
    # Resolving a path and later opening it by name would permit symlink swaps.
    with ExitStack() as stack:
        parent = root
        for part in parts[:-1]:
            parent = os.open(
                part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent
            )
            stack.callback(os.close, parent)
        with _regular_file(parts[-1], parent) as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != item["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {field} ({location!r})")


def inspect_recipe(
    path: str | os.PathLike[str], *, verify_files: bool = False
) -> RecipeInfo:
    """Validate a UTF-8 draft-1 declaration and optionally hash its local files.

    Verification requires descriptor-relative POSIX file access. Source and patch
    paths must stay below the recipe directory without symlinks. Matching bytes
    establish integrity relative to the supplied declaration, not trust in its author.
    No source is imported, executed, patched, or downloaded.

    Raises ValueError for invalid declarations or digest mismatches and OSError
    for inaccessible paths or unsupported filesystem operations.
    """
    recipe = Path(path)
    verified = 0
    with ExitStack() as stack:
        root = None
        if verify_files:
            if (
                os.open not in os.supports_dir_fd
                or not hasattr(os, "O_NOFOLLOW")
                or not hasattr(os, "O_DIRECTORY")
            ):
                raise OSError(
                    "Local verification requires POSIX descriptor-relative file access"
                )
            root = os.open(recipe.parent, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, root)
        with _regular_file(recipe if root is None else recipe.name, root) as stream:
            raw = stream.read(_MAX_RECIPE_BYTES + 1)
        data = _parse(raw)
        source = data["source"]
        if root is not None:
            _verify_file(root, source, "source")
            verified += 1
            for index, patch in enumerate(source.get("patches", [])):
                _verify_file(root, patch, f"source.patches[{index}]")
                verified += 1
    return RecipeInfo(
        id=data["id"],
        version=data["version"],
        origin=source["origin"],
        digest=hashlib.sha256(raw).hexdigest(),
        verified_files=verified,
    )
