"""Shared regressions for failures that affect research results or user files."""

import importlib.util
import json
import os

import pytest

from effode import Storage
from effode.cli import main
from effode.evaluation import compare_success
from effode.recipes import inspect_recipe
from effode.reporting import Measurement, export_report


def test_pairs_follow_task_ids_even_when_results_arrive_out_of_order():
    result = compare_success(
        ["a", "b", "c"],
        method=[("a", True), ("b", False), ("c", False)],
        baseline=[("c", True), ("a", False), ("b", True)],
    )
    assert (result.method_only, result.baseline_only) == (1, 2)
    assert result.difference == -1 / 3


@pytest.mark.parametrize("method", [[("a", True)], [("a", True), ("a", False)]])
def test_omitted_or_repeated_trials_cannot_change_the_denominator(method):
    with pytest.raises(ValueError):
        compare_success(["a", "b"], method=method, baseline=[("a", True), ("b", False)])


def test_shared_dataset_and_job_overrides_resolve_without_writes(tmp_path, monkeypatch):
    for key in list(os.environ):
        if key.startswith("EFFODE_"):
            monkeypatch.delenv(key)
    profile = tmp_path / "lab.toml"
    profile.write_text(
        '[paths]\nhome = "shared"\n[storage]\ndatasets_read_only = true\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("EFFODE_TMP_DIR", str(tmp_path / "scratch"))
    storage = Storage.from_config(profile, results=tmp_path / "private")
    assert storage.datasets_read_only
    assert storage.datasets == tmp_path / "shared/datasets"
    assert storage.tmp == tmp_path / "scratch"
    assert storage.results == tmp_path / "private"
    assert list(tmp_path.iterdir()) == [profile]


def test_misspelled_read_only_policy_cannot_silently_fall_back(tmp_path):
    profile = tmp_path / "lab.toml"
    profile.write_text("[storag]\ndatasets_read_only = true", encoding="utf-8")
    with pytest.raises(ValueError, match="storag"):
        Storage.from_config(profile)


def test_recipe_validation_checks_the_declaration_without_requiring_source_access(
    tmp_path,
):
    path = tmp_path / "recipe.json"
    recipe = {
        "schema_version": "draft-1",
        "id": "tests/method",
        "version": "1",
        "source": {"origin": "author", "location": "unavailable"},
        "runtime": "external",
        "entrypoint": ["never-run"],
        "inputs": "in",
        "outputs": "out",
    }
    path.write_text(json.dumps(recipe), encoding="utf-8")
    assert inspect_recipe(path).id == recipe["id"]
    recipe["entrypoint"] = "invalid shell string"
    path.write_text(json.dumps(recipe), encoding="utf-8")
    with pytest.raises(ValueError, match="entrypoint"):
        inspect_recipe(path)


def test_table_preserves_bounds_and_literal_labels_and_refuses_overwrite(tmp_path):
    csv = tmp_path / "data.csv"
    csv.write_text("label,value,lower,upper\n[A] & B,1.5,1,3\n", encoding="utf-8")
    out = tmp_path / "report"
    args = [
        "report",
        str(csv),
        "--metric",
        "Gain",
        "--unit",
        "%",
        "--interval",
        "range",
        "--output",
        str(out),
    ]
    assert main(args) == 0
    report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    assert report["measurements"][0]["value"] == 1.5
    table = out / "table.tex"
    original = table.read_text(encoding="utf-8")
    assert r"{[A] \& B} & 1.5 & [1, 3]" in original
    csv.write_text("label,value,lower,upper\nchanged,2,1,3\n", encoding="utf-8")
    assert main(args) == 1
    assert table.read_text(encoding="utf-8") == original


def test_csv_cannot_silently_round_a_measurement(tmp_path):
    csv = tmp_path / "data.csv"
    csv.write_text("label,value\ncount,9007199254740993\n", encoding="utf-8")
    with pytest.raises(ValueError, match="round-trip"):
        export_report(csv, metric="Count", output=tmp_path / "report")


def test_figure_export_does_not_publish_a_partial_report(tmp_path):
    out = tmp_path / "report"
    rows = [Measurement("A", 1, 0, 2)]
    if importlib.util.find_spec("matplotlib") is None:
        with pytest.raises(ValueError, match="figures"):
            export_report(
                rows,
                metric="Time",
                interval="range",
                output=out,
                formats=["tex", "pdf"],
            )
        assert not out.exists()
        return

    # Unrepresentable spans would misleadingly plot distinct measurements together.
    with pytest.raises(ValueError, match="Rescale"):
        export_report(
            [Measurement("A", 1e-310), Measurement("B", 2e-310)],
            metric="Time",
            output=out,
            formats=["tex", "pdf"],
        )
    assert not out.exists()
    manifest = export_report(
        rows, metric="Time", interval="range", output=out, formats=["tex", "pdf"]
    )
    assert json.loads(manifest.read_text(encoding="utf-8"))["artifacts"] == [
        "table.tex",
        "figure.pdf",
    ]
    assert (out / "figure.pdf").read_bytes().startswith(b"%PDF-")
