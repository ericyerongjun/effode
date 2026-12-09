"""Storage resolution must be deterministic, explainable, and free of writes."""

import os
import pickle
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from effode.storage import Storage


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for key in tuple(os.environ):
        if key.startswith(("EFFODE_", "XDG_")):
            monkeypatch.delenv(key)
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path))
    for kind in ("CONFIG", "CACHE", "DATA"):
        monkeypatch.setenv(f"XDG_{kind}_HOME", str(tmp_path / kind))
    monkeypatch.setenv("TMPDIR", str(tmp_path / "temp"))
    monkeypatch.chdir(tmp_path)


def test_defaults_have_no_side_effects(tmp_path: Path) -> None:
    # An unrelated working-directory config must not be loaded.
    (tmp_path / "config.toml").write_text("invalid TOML", encoding="utf-8")
    before = dict(os.environ)
    storage = Storage.from_config()
    assert storage.datasets == tmp_path / "DATA/effode/datasets"
    assert storage.results == tmp_path / "DATA/effode/results"
    assert storage.cache == tmp_path / "CACHE/effode/cache"
    assert storage.intermediates == tmp_path / "CACHE/effode/intermediates"
    assert storage.tmp.parent == tmp_path / "temp"
    assert storage.datasets_read_only is False
    assert set(storage.sources.values()) == {"default"}
    assert os.environ == before
    assert list(tmp_path.iterdir()) == [tmp_path / "config.toml"]


def test_linux_ignores_relative_xdg_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_CACHE_HOME", "relative")
    monkeypatch.delenv("XDG_DATA_HOME")
    storage = Storage.from_config()
    assert storage.cache == tmp_path / ".cache/effode/cache"
    assert storage.datasets == tmp_path / ".local/share/effode/datasets"


def test_select_one_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    default = tmp_path / "CONFIG/effode/config.toml"
    default.parent.mkdir(parents=True)
    default.write_text("[storage]\ndatasets_read_only = true", encoding="utf-8")
    assert Storage.from_config().datasets_read_only
    profile = tmp_path / "server.toml"
    profile.write_text('[paths]\ndatasets = "shared"', encoding="utf-8")
    monkeypatch.setenv("EFFODE_CONFIG", str(profile))
    storage = Storage.from_config()
    assert storage.datasets == tmp_path / "shared"
    assert storage.datasets_read_only is False
    assert Storage.from_config(default).datasets_read_only


def test_profile_paths_use_the_profile_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    profile = tmp_path / "profiles/server.toml"
    profile.parent.mkdir()
    profile.write_text(
        '[paths]\nhome = "../workspace"\ndatasets = "${LAB}/data"\n'
        'cache = "~/cache"\n[storage]\ndatasets_read_only = true\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("LAB", "research lab")
    storage = Storage.from_config(profile, results="my runs")
    assert storage.datasets == profile.parent / "research lab/data"
    assert storage.cache == tmp_path / "cache"
    assert storage.results == tmp_path / "my runs"
    assert storage.tmp == tmp_path / "workspace/tmp"
    assert storage.intermediates == tmp_path / "workspace/intermediates"
    assert storage.datasets_read_only
    assert storage.sources == {
        "datasets": f"config:{profile}#paths.datasets",
        "cache": f"config:{profile}#paths.cache",
        "results": "argument:results",
        "intermediates": f"config:{profile}#paths.home",
        "tmp": f"config:{profile}#paths.home",
        "datasets_read_only": f"config:{profile}#storage.datasets_read_only",
    }


def test_override_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    profile = tmp_path / "config.toml"
    profile.write_text('[paths]\nresults = "profile-results"', encoding="utf-8")
    monkeypatch.setenv("EFFODE_HOME", "env-root")
    monkeypatch.setenv("EFFODE_DATASETS_DIR", "shared")
    monkeypatch.setenv("EFFODE_DATASETS_READ_ONLY", "1")
    storage = Storage.from_config(profile)
    assert storage.datasets == tmp_path / "shared"
    assert storage.sources["datasets"] == "env:EFFODE_DATASETS_DIR"
    assert storage.results == tmp_path / "env-root/results"
    assert storage.sources["results"] == "env:EFFODE_HOME"
    assert storage.datasets_read_only
    override = Storage.from_config(
        profile, home="run", tmp="scratch", datasets_read_only=False
    )
    assert override.datasets == tmp_path / "run/datasets"
    assert override.tmp == tmp_path / "scratch"
    assert override.sources["datasets"] == "argument:home"
    assert override.datasets_read_only is False


def test_explicit_missing_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(FileNotFoundError):
        Storage.from_config("missing.toml")
    monkeypatch.setenv("EFFODE_CONFIG", "missing.toml")
    with pytest.raises(FileNotFoundError):
        Storage.from_config()


@pytest.mark.parametrize(
    "document",
    [
        "[bad",
        "[storag]\ndatasets_read_only = true",
        '[path]\nresults = "wrong"',
        'datasets = "misplaced"',
        'paths = "bad"',
        "[paths]\ndatasets = 1",
        '[paths]\nresult = "typo"',
        '[storage]\ndatasets_read_only = "true"',
        "[storage]\nread_only = true",
    ],
)
def test_invalid_profile(tmp_path: Path, document: str) -> None:
    profile = tmp_path / "bad.toml"
    profile.write_text(document, encoding="utf-8")
    with pytest.raises(ValueError, match=r"bad\.toml"):
        Storage.from_config(profile)


@pytest.mark.parametrize(
    "value", ["", "   ", "${EFFODE_UNSET}/data", "${BAD", "${X:-fallback}", "a\x00b"]
)
def test_invalid_path(value: str) -> None:
    with pytest.raises(ValueError, match="argument:datasets"):
        Storage.from_config(datasets=value)


def test_invalid_environment_boolean(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EFFODE_DATASETS_READ_ONLY", "maybe")
    with pytest.raises(ValueError, match="EFFODE_DATASETS_READ_ONLY"):
        Storage.from_config()


def test_resolved_settings_can_travel_to_workers() -> None:
    storage = Storage.from_config()
    restored = pickle.loads(pickle.dumps(storage))
    assert restored == storage
    assert restored.sources == storage.sources
    with pytest.raises(FrozenInstanceError):
        storage.tmp = Path("other")  # type: ignore[misc]
    with pytest.raises(TypeError):
        storage.sources["tmp"] = "other"  # type: ignore[index]
