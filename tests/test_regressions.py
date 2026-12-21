"""Shared regressions for failures that affect research results or user files."""

import asyncio
import importlib.util
import json
import os
import time
import tomllib
from pathlib import Path

import pytest

from effode import Storage, Task, evaluate, prepare
from effode.brainstorm import brainstorm
from effode.cli import main
from effode.data import read_records
from effode.data_agent import with_workspace
from effode.evaluation import compare_success
from effode.papers import Vault
from effode.recipes import inspect_recipe
from effode.reporting import Measurement, export_report
from effode.toolace import first_turns
from effode.verify import verify_idea


@pytest.mark.skipif(
    not os.getenv("EFFODE_TEST_IMAGE"), reason="needs local Alpine image"
)
def test_background_trials_isolate_scratch_failures_and_claims(
    tmp_path, monkeypatch, capsys
):
    image = os.environ["EFFODE_TEST_IMAGE"]
    for key in list(os.environ):
        if key.startswith("EFFODE_"):
            monkeypatch.delenv(key)
    profile = tmp_path / "storage.toml"
    profile.write_text('[paths]\nhome = "."\n', encoding="utf-8")
    monkeypatch.setenv("EFFODE_CONFIG", str(profile))

    def cli(*args):
        code = main(["baseline", *args])
        out, err = capsys.readouterr()
        assert code == 0, err
        return json.loads(out)

    # Each worker must be able to create the same private directory exclusively.
    monkeypatch.setenv("EFFODE_PRIVATE_SENTINEL", "host-only")
    command = """test "$(id -u)" = 65534
        test -z "$EFFODE_PRIVATE_SENTINEL"
        test ! -e /var/run/docker.sock
        test ! -e /sys/class/net/eth0
        awk '$2 == "/" && $4 ~ /^ro,/ { found=1 } END { exit !found }' /proc/mounts
        mkdir /tmp/trial
        sleep 1
        sed 's/"input"/"prediction"/' > /tmp/trial/output
        cat /tmp/trial/output"""
    target = {"citation": "Table 1", "value": 1, "tolerance": 0}
    trials = []
    for label in ("original", "adapted", "failed"):
        reference = "other" if label == "adapted" else "answer"
        prepare([Task("1", "answer", reference)], output=tmp_path / label)
        trials.append(
            {
                "label": label,
                "protocol": "original" if label == "original" else "adapted",
                "source": "regression",
                "tasks": label,
                "image": image,
                "command": ["/bin/sh", "-exc", command],
                "metric": "exact_match",
            }
        )
    trials[0]["target"] = target
    # A process can fail even after writing a valid, complete prediction stream.
    trials[2]["command"][-1] += "\necho failed >&2\nexit 7"
    batch = {
        "job": {"cpus": 0.25, "memory_mib": 64, "disk_mib": 1},
        "reserve": {"cpus": 0.25, "memory_mib": 64, "disk_mib": 1},
        "max_parallel": 2,
        "timeout_seconds": 30,
        "trials": trials,
    }
    path = tmp_path / "batch.json"
    path.write_text(json.dumps(batch), encoding="utf-8")
    root = cli("plan", str(path))["directory"]
    assert cli("status", root)["state"] == "awaiting_approval"
    result = cli("start", root, "--approved")
    deadline = time.monotonic() + 90
    while result["state"] == "running":
        if time.monotonic() >= deadline:
            cli("cancel", root)
            pytest.fail(f"Baseline supervisor stalled: {result}")
        time.sleep(0.2)
        result = cli("status", root)

    for row in result["trials"]:
        if row["state"] != "completed":
            log = Path(row["directory"]) / "stderr.log"
            print(row, log.read_text(encoding="utf-8") if log.exists() else "")
    assert result["state"] == "failed", result
    original, adapted, failed = result["trials"]
    assert [row["state"] for row in result["trials"]] == [
        "completed",
        "completed",
        "failed",
    ], result
    assert max(original["started"], adapted["started"]) < min(
        original["finished"], adapted["finished"]
    )
    assert original["published"] == target and original["within_tolerance"]
    assert adapted["value"] == 0 and "published" not in adapted
    folder = Path(failed["directory"])
    assert "failed" in (folder / "stderr.log").read_text(encoding="utf-8")
    assert (folder / "predictions.partial.jsonl").stat().st_size > 0
    assert not (folder / "predictions.jsonl").exists()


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


def test_local_verify_and_brainstorm_work_without_a_model_key(monkeypatch, capsys):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    matched = verify_idea(left="1/2", right="0.5")
    mismatched = verify_idea(left="1/2", right="1/3", model=True)
    assert matched["local"]["equivalent"] is True
    assert mismatched["local"]["equivalent"] is False
    assert (
        verify_idea(left="pi", right="3.141592653589793")["local"]["equivalent"] is True
    )
    assert verify_idea(left="1e3", right="1000")["local"]["equivalent"] is True
    assert verify_idea(left="1e-3", right="0.001")["local"]["equivalent"] is True
    assert verify_idea(left="{1,1,2}", right="{1,2}")["local"]["equivalent"] is True
    assert verify_idea(left="{1/2,0.5}", right="{0.5}")["local"]["equivalent"] is True
    assert verify_idea(left="x+y", right="2*x+0.25")["local"]["equivalent"] is False
    assert mismatched["model"]["status"] == "unavailable"
    assert "model unavailable" in mismatched["model"]["detail"]
    plan = brainstorm("How should we ablate the retrieval step?")
    assert plan["mode"]["mode"] == "mat"
    assert plan["hypotheses"]
    assert plan["model"]["status"] == "unavailable"
    assert main(["verify", "--left", "1/2", "--right", "0.5", "--json"]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed["local"]["equivalent"] is True
    assert (
        main(["brainstorm", "How should we ablate the retrieval step?", "--json"]) == 0
    )
    discussed = json.loads(capsys.readouterr().out)
    assert discussed["model"]["status"] == "unavailable"


def test_optional_model_review_uses_the_supplied_client(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")

    def fake_complete(messages, timeout=60):
        del messages, timeout
        return '{"verdict":"correct","report":"local check already agreed"}'

    monkeypatch.setattr("effode.verify._deepseek.complete", fake_complete)
    result = verify_idea(left="1/2", right="0.5", model=True)
    assert result["local"]["equivalent"] is True
    assert result["model"] == {
        "status": "correct",
        "detail": "local check already agreed",
    }


_ARXIV_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/1234.56789v1</id>
    <title>Memory Augmented Agents</title>
    <summary>A paper about agent memory and retrieval augmented generation.</summary>
    <published>2024-01-02T00:00:00Z</published>
    <author><name>Ada Lovelace</name></author>
  </entry>
</feed>
"""


def test_paper_vault_stays_private_and_search_covers_notes(
    tmp_path, monkeypatch, capsys
):
    for key in list(os.environ):
        if key.startswith("EFFODE_") or key in {"DEEPSEEK_API_KEY", "HF_TOKEN"}:
            monkeypatch.delenv(key, raising=False)
    home = tmp_path / "home"
    monkeypatch.setenv("EFFODE_HOME", str(home))
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    monkeypatch.chdir(checkout)

    def fake_fetch(url, **_kwargs):
        if "daily_papers" in url:
            return json.dumps(
                [
                    {
                        "paper": {
                            "id": "1234.56789",
                            "title": "Memory Augmented Agents",
                            "summary": "A paper about agent memory.",
                            "authors": [{"name": "Ada Lovelace"}],
                            "publishedAt": "2024-01-02T00:00:00Z",
                        }
                    }
                ]
            ).encode()
        if "arxiv.org/pdf/" in url:
            return b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
        if "export.arxiv.org" in url:
            assert "ti_abs" not in url
            if "5555.00001" in url:
                return (
                    _ARXIV_FEED.replace("1234.56789", "5555.00001")
                    .replace("Memory Augmented Agents", "DOI Routed Paper")
                    .encode()
                )
            return _ARXIV_FEED.encode()
        raise AssertionError(url)

    monkeypatch.setattr("effode.papers._fetch", fake_fetch)

    discovered = json.loads(
        _cli(capsys, "papers", "discover", "--topic", "Agent Memory", "--json")
    )
    assert discovered["papers"][0]["arxiv_id"] == "1234.56789"
    assert discovered["papers"][0]["already_imported"] is False
    daily = json.loads(
        _cli(capsys, "papers", "discover", "--source", "huggingface", "--json")
    )
    assert daily["papers"][0]["arxiv_id"] == "1234.56789"

    added = json.loads(_cli(capsys, "papers", "add", "--arxiv", "1234.56789", "--json"))
    assert added["arxiv_id"] == "1234.56789"
    assert {"Agent Memory", "RAG"} <= {tag["name"] for tag in added["tags"]}
    assert added["explanation"].startswith("### Overview")
    vault = home / "papers"
    assert Path(added["pdf_path"]).is_relative_to(vault)
    assert (vault / "vault.sqlite3").is_file()
    assert list(checkout.iterdir()) == []

    note = "private retrieval observation"
    assert main(["papers", "note", str(added["id"]), "--content", note, "--json"]) == 0
    capsys.readouterr()
    found = json.loads(_cli(capsys, "papers", "search", "observation", "--json"))
    assert [paper["id"] for paper in found["papers"]] == [added["id"]]
    shown = json.loads(_cli(capsys, "papers", "show", str(added["id"]), "--json"))
    assert shown["notes"][0]["content"] == note
    listed = json.loads(_cli(capsys, "papers", "list", "--json"))
    assert listed["vault"] == str(vault.resolve())
    starred = json.loads(
        _cli(
            capsys,
            "papers",
            "update",
            str(added["id"]),
            "--starred",
            "--read-status",
            "reading",
            "--json",
        )
    )
    assert starred["starred"] is True
    assert starred["read_status"] == "reading"
    marked = json.loads(_cli(capsys, "papers", "list", "--starred", "--json"))
    assert [paper["id"] for paper in marked["papers"]] == [added["id"]]
    assert Vault.open().get(added["id"])["title"] == "Memory Augmented Agents"

    local_pdf = tmp_path / "Local Notes.pdf"
    local_pdf.write_bytes(b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n")
    uploaded = json.loads(
        _cli(capsys, "papers", "add", "--pdf", str(local_pdf), "--json")
    )
    assert Path(uploaded["pdf_path"]).is_relative_to(vault)
    assert uploaded["title"]

    stored_pdf = Path(added["pdf_path"])
    original_pdf = stored_pdf.read_bytes()
    cited = tmp_path / "commentary-1234.56789.pdf"
    cited.write_bytes(b"%PDF-1.1\nDIFFERENT commentary\n%%EOF\n")
    assert main(["papers", "add", "--pdf", str(cited), "--json"]) == 1
    assert "already in the vault" in capsys.readouterr().err
    assert stored_pdf.read_bytes() == original_pdf

    protected = Storage.from_config(datasets=vault, datasets_read_only=True)
    readonly = Vault.open(vault, storage=protected, create=False)
    assert readonly.get(added["id"])["title"] == "Memory Augmented Agents"
    with pytest.raises(ValueError, match="read-only"):
        readonly.add_note(added["id"], "must not write")

    duplicate = main(["papers", "add", "--arxiv", "1234.56789", "--json"])
    err = capsys.readouterr().err
    assert duplicate == 1
    assert "already in the vault" in err

    routed = json.loads(
        _cli(
            capsys,
            "papers",
            "add",
            "--doi",
            "10.48550/arXiv.5555.00001",
            "--no-download",
            "--json",
        )
    )
    assert routed["arxiv_id"] == "5555.00001"
    assert routed["doi"] == "10.48550/arXiv.5555.00001"
    assert routed["title"] == "DOI Routed Paper"


def test_project_vault_and_localhost_ui_stay_off_the_research_tree(
    tmp_path, monkeypatch
):
    import threading
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    from effode._ui import classify_paper_ref, make_server
    from effode.project import init_project
    from effode.storage import Storage

    for key in list(os.environ):
        if key.startswith("EFFODE_"):
            monkeypatch.delenv(key, raising=False)
    home = tmp_path / "home"
    research = tmp_path / "research"
    research.mkdir()
    monkeypatch.setenv("EFFODE_HOME", str(home))
    project = init_project("retrieval", research)
    assert project.vault.is_relative_to(home)
    assert list(research.iterdir()) == []
    nested = research / "storage"
    monkeypatch.setenv("EFFODE_HOME", str(nested))
    with pytest.raises(ValueError, match="outside the research directory"):
        init_project("nested", research)
    assert list(research.iterdir()) == []
    monkeypatch.setenv("EFFODE_HOME", str(home))
    assert classify_paper_ref("hep-th/9901001") == ("arxiv", "hep-th/9901001")
    assert classify_paper_ref("https://arxiv.org/abs/1706.03762")[0] == "arxiv"
    assert classify_paper_ref("10.1038/nature14539") == ("doi", "10.1038/nature14539")

    server = make_server(project, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        base = f"http://{host}:{port}"
        page = urlopen(base + "/", timeout=5).read().decode()
        assert "Private research bench" in page
        assert "New Chat" in page
        assert "Auto" in page and "Mat" in page and "Opt" in page
        listed = json.loads(urlopen(base + "/api/papers", timeout=5).read().decode())
        assert listed["papers"] == []
        empty_chats = json.loads(
            urlopen(base + "/api/chats", timeout=5).read().decode()
        )
        assert empty_chats["chats"] == []
        local_pdf = tmp_path / "bench.pdf"
        local_pdf.write_bytes(b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n")

        def fake_fetch(url, **_kwargs):
            if "export.arxiv.org" in url:
                return _ARXIV_FEED.encode()
            if "arxiv.org/pdf/" in url:
                return b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
            raise AssertionError(url)

        monkeypatch.setattr("effode.papers._fetch", fake_fetch)
        remote = json.loads(
            urlopen(
                Request(
                    base + "/api/papers/add",
                    data=json.dumps(
                        {"pdf": "https://arxiv.org/pdf/1234.56789.pdf"}
                    ).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert remote["arxiv_id"] == "1234.56789"
        added = json.loads(
            urlopen(
                Request(
                    base + "/api/papers/add",
                    data=json.dumps({"pdf": str(local_pdf)}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        starred = json.loads(
            urlopen(
                Request(
                    base + "/api/papers/update",
                    data=json.dumps(
                        {
                            "paper_id": added["id"],
                            "starred": True,
                            "read_status": "reading",
                        }
                    ).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert starred["starred"] is True
        collection = json.loads(
            urlopen(
                Request(
                    base + "/api/collections",
                    data=json.dumps({"name": "reading"}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        grouped = json.loads(
            urlopen(
                Request(
                    base + "/api/collections/add",
                    data=json.dumps(
                        {"collection_id": collection["id"], "paper_id": added["id"]}
                    ).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert grouped["paper_count"] == 1
        detail = json.loads(
            urlopen(base + f"/api/papers/{added['id']}", timeout=5).read().decode()
        )
        assert detail["read_status"] == "reading"
        catalog = json.loads(
            urlopen(base + "/api/catalog?q=dabench", timeout=5).read().decode()
        )
        assert any(entry["id"] == "dabench" for entry in catalog["entries"])
        checked = json.loads(
            urlopen(
                Request(
                    base + "/api/verify",
                    data=json.dumps({"left": "1/2", "right": "0.5"}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert checked["local"]["equivalent"] is True
        started = json.loads(
            urlopen(
                Request(
                    base + "/api/chats",
                    data=json.dumps(
                        {"message": "How should we ablate the retrieval step?"}
                    ).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert [row["role"] for row in started["messages"]] == ["user", "assistant"]
        assert "planning scaffold" in started["messages"][1]["content"]
        continued = json.loads(
            urlopen(
                Request(
                    base + f"/api/chats/{started['id']}",
                    data=json.dumps({"message": "The metric is accuracy."}).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert len(continued["messages"]) == 4
        follow_up = continued["messages"][3]["content"]
        assert "Noted: The metric is accuracy." in follow_up
        assert "How should we ablate the retrieval step?" in follow_up
        assert "The proposed change in" not in follow_up
        assert "metric, and success threshold" not in follow_up
        checked_chat = json.loads(
            urlopen(
                Request(
                    base + "/api/chats",
                    data=json.dumps(
                        {
                            "message": "x^2-1 = (x-1)*(x+1)",
                            "mode": "mat",
                        }
                    ).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert checked_chat["messages"][1]["mode"] == "mat"
        assert "Local check: equivalent" in checked_chat["messages"][1]["content"]
        assert "planning scaffold" not in checked_chat["messages"][1]["content"]
        (research / "method.py").write_text("VALUE = 1\n", encoding="utf-8")
        workspace_chat = json.loads(
            urlopen(
                Request(
                    base + "/api/chats",
                    data=json.dumps(
                        {
                            "message": "Review the files in this research project.",
                            "mode": "opt",
                        }
                    ).encode(),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                ),
                timeout=5,
            )
            .read()
            .decode()
        )
        assert workspace_chat["messages"][1]["mode"] == "opt"
        assert "method.py" in workspace_chat["messages"][1]["content"]
        assert (research / "method.py").read_text(encoding="utf-8") == "VALUE = 1\n"
        saved = json.loads(urlopen(base + "/api/chats", timeout=5).read().decode())
        assert saved["chats"][0]["id"] == workspace_chat["id"]
        blocked = Request(
            base + "/api/papers/note",
            data=json.dumps({"paper_id": 1, "content": "cross-site"}).encode(),
            headers={
                "Content-Type": "text/plain",
                "Origin": "https://evil.example",
            },
            method="POST",
        )
        with pytest.raises(HTTPError) as rejected:
            urlopen(blocked, timeout=5)
        assert rejected.value.code == 400
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    protected = Storage.from_config(
        home=home, datasets=project.vault.parent, datasets_read_only=True
    )
    locked = make_server(project, port=0, storage=protected)
    locked_thread = threading.Thread(target=locked.serve_forever, daemon=True)
    locked_thread.start()
    try:
        host, port = locked.server_address[:2]
        paths = json.loads(
            urlopen(f"http://{host}:{port}/api/paths", timeout=5).read().decode()
        )
        assert paths["datasets_read_only"] is True
        refused = Request(
            f"http://{host}:{port}/api/papers/note",
            data=json.dumps({"paper_id": 1, "content": "must not write"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(HTTPError) as blocked_write:
            urlopen(refused, timeout=5)
        assert blocked_write.value.code == 400
        refused_chat = Request(
            f"http://{host}:{port}/api/chats",
            data=json.dumps({"message": "must not write"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(HTTPError) as blocked_chat:
            urlopen(refused_chat, timeout=5)
        assert blocked_chat.value.code == 400
    finally:
        locked.shutdown()
        locked.server_close()
        locked_thread.join(timeout=5)
    assert (project.vault / "vault.sqlite3").is_file()
    assert (project.record.parent / "chats.sqlite3").is_file()
    assert project.runs.is_dir()
    planned = project.runs / "baseline-review"
    planned.mkdir()
    (planned / "plan.json").write_text(
        json.dumps({"schema_version": 1, "directory": str(planned)}),
        encoding="utf-8",
    )
    from effode.project import list_runs

    prepared = project.runs / "run-local"
    prepared.mkdir()
    (prepared / "tasks.json").write_text("{}", encoding="utf-8")
    runs = list_runs(project)
    assert runs == [
        {"directory": str(planned), "state": "awaiting_approval", "trials": []},
        {"directory": str(prepared), "state": "prepared", "trials": []},
    ]
    assert [path.name for path in research.iterdir()] == ["method.py"]
    assert (research / "method.py").read_text(encoding="utf-8") == "VALUE = 1\n"


def _cli(capsys, *args):
    assert main(list(args)) == 0
    out, err = capsys.readouterr()
    assert err == ""
    return out
