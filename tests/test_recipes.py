"""Contract tests for offline declaration inspection and file verification."""

import hashlib
import json
import os
from dataclasses import FrozenInstanceError
from importlib.resources import files
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from effode.recipes import inspect_recipe


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


@pytest.fixture
def declaration():
    return {
        "schema_version": "draft-1",
        "id": "tests/method",
        "version": "1",
        "source": {
            "origin": "original",
            "location": "source.bin",
            "sha256": digest(b"data"),
        },
        "runtime": "external",
        "entrypoint": ["must-never-execute"],
        "inputs": "input-v1",
        "outputs": "output-v1",
    }


def write(directory: Path, recipe: dict) -> Path:
    path = directory / "recipe.json"
    path.write_text(json.dumps(recipe, indent=2) + "\n", encoding="utf-8")
    return path


def test_packaged_schema_is_valid():
    schema = (
        files("effode")
        .joinpath("schemas")
        .joinpath("baseline-recipe.draft-1.schema.json")
    )
    Draft202012Validator.check_schema(json.loads(schema.read_text(encoding="utf-8")))


def test_inspection_hashes_exact_bytes_without_acquiring_assets(tmp_path, declaration):
    declaration["source"]["location"] = "https://invalid.invalid/source"
    path = write(tmp_path, declaration)
    info = inspect_recipe(str(path))
    assert (info.id, info.version, info.origin) == ("tests/method", "1", "original")
    assert info.digest == digest(path.read_bytes())
    assert info.verified_files == 0
    with pytest.raises(FrozenInstanceError):
        info.version = "changed"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"schema_version": "future"}, "schema_version"),
        ({"entrypoint": "shell expression"}, "entrypoint"),
        ({"source": {}}, "location"),
        ({"id": "unnamespaced"}, "id"),
        ({"id": "tests/method\n"}, "id"),
        ({"foreign_field": "private"}, "additionalProperties"),
    ],
)
def test_schema_errors(tmp_path, declaration, change, message):
    with pytest.raises(ValueError, match=message) as caught:
        inspect_recipe(write(tmp_path, declaration | change))
    assert "private" not in str(caught.value)


def test_digest_must_be_exactly_64_hex_digits(tmp_path, declaration):
    declaration["source"]["sha256"] += "\n"
    with pytest.raises(ValueError, match="sha256"):
        inspect_recipe(write(tmp_path, declaration))


@pytest.mark.parametrize(
    "value",
    [
        b'{"x":1,"x":2}',
        b'{"x":NaN}',
        b'{"x":1e400}',
        b'{"x":"\\ud800"}',
        b'{"x":"\xff"}',
        b'{"x":',
    ],
)
def test_invalid_json_in_freeform_defaults(tmp_path, declaration, value):
    path = write(tmp_path, declaration)
    path.write_bytes(path.read_bytes().rstrip()[:-1] + b', "defaults":' + value + b"}")
    with pytest.raises(ValueError, match="Invalid UTF-8 JSON"):
        inspect_recipe(path)


def test_oversized_declaration(tmp_path):
    path = tmp_path / "large"
    path.write_bytes(b" " * (4 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="limit"):
        inspect_recipe(path)


posix = pytest.mark.skipif(
    os.name != "posix", reason="requires descriptor-relative opens"
)


@posix
def test_checks_source_and_each_patch_relative_to_recipe(
    tmp_path, declaration, monkeypatch
):
    directory = tmp_path / "inputs"
    directory.mkdir()
    monkeypatch.chdir(tmp_path)
    (directory / "source.bin").write_bytes(b"data")
    patches = directory / "patches"
    patches.mkdir()
    declaration["source"]["patches"] = []
    for name in ("first", "second"):
        payload = name.encode()
        (patches / name).write_bytes(payload)
        declaration["source"]["patches"].append(
            {"location": f"patches/{name}", "sha256": digest(payload), "reason": name}
        )
    path = write(directory, declaration)
    assert inspect_recipe(path, verify_files=True).verified_files == 3
    (patches / "second").write_bytes(b"changed")
    with pytest.raises(ValueError, match=r"SHA-256 mismatch for source\.patches\[1\]"):
        inspect_recipe(path, verify_files=True)
    (directory / "source.bin").write_bytes(b"changed")
    with pytest.raises(ValueError, match=r"SHA-256 mismatch for source \("):
        inspect_recipe(path, verify_files=True)


@posix
@pytest.mark.parametrize(
    "location",
    [
        "../outside",
        "/absolute",
        "nested/../outside",
        r"C:\\x",
        "https://invalid/x",
        ".",
    ],
)
def test_rejects_nonlocal_or_traversing_references(tmp_path, declaration, location):
    declaration["source"]["location"] = location
    with pytest.raises(ValueError, match="local file"):
        inspect_recipe(write(tmp_path, declaration), verify_files=True)


@posix
def test_rejects_symlinks_in_each_path_component(tmp_path, declaration):
    root = tmp_path / "root"
    root.mkdir()
    (tmp_path / "outside").write_bytes(b"data")
    (root / "file").symlink_to(tmp_path / "outside")
    (root / "dir").symlink_to(tmp_path, target_is_directory=True)
    for location in ("file", "dir/outside"):
        declaration["source"]["location"] = location
        with pytest.raises((OSError, ValueError)):
            inspect_recipe(write(root, declaration), verify_files=True)


@posix
def test_missing_and_nonregular_inputs(tmp_path, declaration):
    path = write(tmp_path, declaration)
    with pytest.raises(FileNotFoundError):
        inspect_recipe(path, verify_files=True)
    fifo = tmp_path / "source.bin"
    os.mkfifo(fifo)
    with pytest.raises(ValueError, match="regular file"):
        inspect_recipe(path, verify_files=True)
    with pytest.raises(ValueError, match="regular file"):
        inspect_recipe(fifo)


def test_verification_fails_closed_when_descriptor_access_is_unavailable(
    tmp_path, declaration, monkeypatch
):
    path = write(tmp_path, declaration)
    monkeypatch.setattr(os, "supports_dir_fd", set())
    with pytest.raises(OSError, match="descriptor-relative"):
        inspect_recipe(path, verify_files=True)
