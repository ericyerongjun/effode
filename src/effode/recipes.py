"""Inspect a baseline declaration without running or fetching its implementation."""

from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from pathlib import Path
from typing import Any, cast

from jsonschema import Draft202012Validator

_MAX_RECIPE_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class RecipeInfo:
    """Method identity declared by the recipe."""

    id: str
    version: str
    origin: str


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


def inspect_recipe(path: str | os.PathLike[str]) -> RecipeInfo:
    """Validate a draft-1 declaration without opening or running referenced files."""
    recipe = Path(path)
    if not stat.S_ISREG(recipe.lstat().st_mode):
        raise ValueError(f"Expected a regular recipe file: {recipe}")
    with recipe.open("rb") as stream:
        data = _parse(stream.read(_MAX_RECIPE_BYTES + 1))
    return RecipeInfo(
        id=data["id"], version=data["version"], origin=data["source"]["origin"]
    )
