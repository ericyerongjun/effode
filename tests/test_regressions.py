"""Shared regressions for failures that affect research results or user files."""

import asyncio
import importlib.util
import json
import os
import tomllib

import pytest

from effode import Storage, Task, evaluate, prepare
from effode.cli import main
from effode.data import read_records
from effode.data_agent import with_workspace
from effode.evaluation import compare_success
from effode.recipes import inspect_recipe
from effode.reporting import Measurement, export_report
from effode.toolace import first_turns


def test_mcp_preserves_workspace_and_dataset_boundaries(tmp_path, monkeypatch):
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    folder = tmp_path / "shared"
    folder.mkdir()
    (tmp_path / "private.md").write_text("unpublished", encoding="utf-8")
    draft = folder / "paper.md"
    draft.write_text("original", encoding="utf-8")
    protected = folder / "inputs"
    protected.mkdir()
    # A desktop client may launch the server without the setup shell's policy.
    monkeypatch.setenv("EFFODE_DATASETS_DIR", str(protected))
    monkeypatch.setenv("EFFODE_DATASETS_READ_ONLY", "true")
    assert (
        main(["mcp", "--workspace", str(folder), "--install-codex", str(tmp_path)]) == 0
    )
    config = (tmp_path / ".codex/config.toml").read_text(encoding="utf-8")
    settings = tomllib.loads(config)["mcp_servers"]["effode"]
    monkeypatch.delenv("EFFODE_DATASETS_DIR")
    monkeypatch.delenv("EFFODE_DATASETS_READ_ONLY")
    server = StdioServerParameters(command=settings["command"], args=settings["args"])

    async def check():
        async with stdio_client(server) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = await client.list_tools()
            assert not any(t.name.startswith("zotero_") for t in tools.tools)
            read = await client.call_tool("read_text", {"path": "paper.md"})
            assert read.structuredContent["text"] == "original"
            outside = await client.call_tool("read_text", {"path": "../private.md"})
            overwrite = await client.call_tool(
                "write_draft", {"output": "paper.md", "text": "changed"}
            )
            dataset = await client.call_tool(
                "write_draft", {"output": "inputs/new.md", "text": "changed"}
            )
            assert outside.isError and overwrite.isError and dataset.isError

    asyncio.run(check())
    assert draft.read_text(encoding="utf-8") == "original"
    assert not (protected / "new.md").exists()


def test_failed_analysis_cleans_only_its_own_scratch(tmp_path):
    store = Storage.from_config(home=tmp_path)
    store.datasets.mkdir()
    table = store.datasets / "input.csv"
    table.write_text("original", encoding="utf-8")
    store.tmp.mkdir()
    other_job = store.tmp / "other"
    other_job.mkdir()

    def fail(request, files, scratch):
        (scratch / "intermediate").write_text("temporary", encoding="utf-8")
        raise RuntimeError("interrupted")

    with pytest.raises(RuntimeError, match="interrupted"):
        with_workspace(fail, storage=store)({"files": {"table": table.name}})
    assert list(store.tmp.iterdir()) == [other_job]
    assert table.read_text(encoding="utf-8") == "original"


def test_future_turns_stay_private_even_when_used_to_select_tasks(tmp_path):
    messages = [
        {"from": "user", "value": "request"},
        {"from": "assistant", "value": "target"},
        {"from": "tool", "value": "private observation"},
    ]
    tasks = first_turns(
        [{"system": "instructions", "conversations": messages}], has_tool_response=True
    )
    directory = prepare(tasks, output=tmp_path / "run")
    assert list(read_records(directory / "inputs.jsonl")) == [
        {
            "id": "toolace:0",
            "input": {"system": "instructions", "conversations": messages[:1]},
        }
    ]
    assert list(read_records(directory / "references.jsonl")) == [
        {"id": "toolace:0", "reference": "target"}
    ]


def test_pairs_follow_task_ids_even_when_results_arrive_out_of_order(tmp_path):
    ids = ["a", "b", "c"]
    directory = prepare(
        (Task(key, key, key.upper()) for key in ids), output=tmp_path / "tasks"
    )
    (directory / "predictions.jsonl").write_text(
        '{"id":"c","prediction":"B"}\n{"id":"a","prediction":"A"}\n{"id":"b","prediction":"C"}\n',
        encoding="utf-8",
    )
    scores = tmp_path / "scores.jsonl"
    assert evaluate(directory, label="method", scores=scores).value == 1 / 3
    result = compare_success(
        ids,
        method=((row["id"], row["score"]) for row in read_records(scores)),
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
