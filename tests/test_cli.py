"""Exercise the installed CLI and module entry point from outside the checkout."""

import json
import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path


def invoke(directory: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith("EFFODE_")}
    env["XDG_CONFIG_HOME"] = str(directory)
    return subprocess.run(
        [sys.executable, "-I", "-m", "effode", *args],
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_version(tmp_path: Path) -> None:
    result = invoke(tmp_path, "--version")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"effode {version('effode')}"


def test_paths_are_machine_readable_and_do_not_create_directories(
    tmp_path: Path,
) -> None:
    result = invoke(
        tmp_path, "paths", "--home", "work", "--datasets-read-only", "--json"
    )
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["settings"]["results"] == str((tmp_path / "work/results").resolve())
    assert data["settings"]["datasets_read_only"] is True
    assert data["sources"]["results"] == "argument:home"
    assert not (tmp_path / "work").exists()


def test_cli_profile_error_is_actionable(tmp_path: Path) -> None:
    result = invoke(tmp_path, "paths", "--config", "absent.toml", "--json")
    assert result.returncode == 1
    assert not result.stdout
    assert "absent.toml" in json.loads(result.stderr)["error"]


def test_invalid_recipe_is_reported_without_traceback(tmp_path: Path) -> None:
    (tmp_path / "invalid.json").write_text("{}", encoding="utf-8")
    result = invoke(tmp_path, "recipe", "validate", "invalid.json")
    assert result.returncode == 1
    assert "required" in result.stderr.lower()
    assert "Traceback" not in result.stderr
    assert not result.stdout


def test_unknown_command_is_usage_error(tmp_path: Path) -> None:
    result = invoke(tmp_path, "unknown")
    assert result.returncode == 2


def test_report_from_existing_results(tmp_path: Path) -> None:
    (tmp_path / "scores.csv").write_text("label,value\na,3.5\n", encoding="utf-8")
    args = (
        "report",
        "scores.csv",
        "--metric",
        "Latency",
        "--unit",
        "ms",
        "--output",
        "paper",
        "--json",
    )
    result = invoke(tmp_path, *args)
    assert result.returncode == 0, result.stderr
    manifest = Path(json.loads(result.stdout)["manifest"])
    assert manifest.samefile(tmp_path / "paper/report.json")
    assert "Latency (ms)" in (manifest.parent / "table.tex").read_text("utf-8")
    repeated = invoke(tmp_path, *args)
    assert repeated.returncode == 1
    assert "new report directory" in json.loads(repeated.stderr)["error"]


def test_recipe_cannot_forge_terminal_output(tmp_path: Path) -> None:
    declaration = {
        "schema_version": "draft-1",
        "id": "tests/terminal",
        "version": "1\nFiles verified 999\x1b[2J",
        "source": {"origin": "original", "location": "absent", "sha256": "0" * 64},
        "runtime": "external",
        "entrypoint": ["unused"],
        "inputs": "in",
        "outputs": "out",
    }
    path = tmp_path / "recipe.json"
    path.write_text(json.dumps(declaration), encoding="utf-8")
    result = invoke(tmp_path, "recipe", "validate", str(path))
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.splitlines()) == 3
    assert "\x1b" not in result.stdout
    assert result.stdout.rstrip().endswith("skipped")
    structured = invoke(tmp_path, "recipe", "validate", str(path), "--json")
    assert json.loads(structured.stdout)["version"] == declaration["version"]
