"""Validate shared measurement semantics and report publication."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from effode.reporting import Measurement, export_report


def test_csv_and_table_share_evidence(tmp_path: Path) -> None:
    path = tmp_path / "input.csv"
    data = "value,label,upper,lower\n1.25,alpha_1,2,1\n-4,[B] & C,-3,-5\n"
    path.write_bytes(data.encode("utf-8-sig"))
    manifest = export_report(
        path,
        metric="Change",
        unit="%",
        interval="95% CI",
        output=tmp_path / "nested/results",
        source="run-17",
    )
    evidence = json.loads(manifest.read_text("utf-8"))
    assert evidence["source"] == "run-17"
    assert evidence["input_csv_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert [row["value"] for row in evidence["measurements"]] == [1.25, -4]
    table = (manifest.parent / "table.tex").read_bytes()
    assert evidence["artifacts_sha256"] == {
        "table.tex": hashlib.sha256(table).hexdigest()
    }
    text = table.decode()
    assert r"Change (\%) & 95\% CI" in text
    assert r"{alpha\_1} & 1.25 & [1, 2]" in text
    assert r"{[B] \& C} & -4 & [-5, -3]" in text


def test_literal_tex_and_no_overwrite(tmp_path: Path) -> None:
    out = tmp_path / "report"
    rows = [Measurement(r"\input{x} #$~^", 1)]
    export_report(iter(rows), metric="Time", output=out)
    table = (out / "table.tex").read_text("utf-8")
    assert (
        r"\textbackslash{}input\{x\} \#\$\textasciitilde{}\textasciicircum{}" in table
    )
    with pytest.raises(FileExistsError):
        export_report(rows, metric="Other", output=out)
    assert (out / "table.tex").read_text("utf-8") == table


@pytest.mark.parametrize(
    "args",
    [
        ("", 1),
        ("a\nb", 1),
        ("a", True),
        ("a", float("nan")),
        ("a", float("inf")),
        ("a", 1, 0, None),
        ("a", 1, 2, 3),
        ("a", 1, 0, float("inf")),
        ("a", 2**53 + 1),
    ],
)
def test_invalid_measurements(args):
    with pytest.raises(ValueError):
        Measurement(*args)


@pytest.mark.parametrize(
    ("rows", "interval"),
    [
        ([], None),
        ([Measurement("a", 1), Measurement(" a ", 2)], None),
        ([Measurement("a", 1, 0, 2)], None),
        ([Measurement("a", 1)], "range"),
        ([Measurement("a", 1), Measurement("b", 2, 1, 3)], "range"),
    ],
)
def test_invalid_groups_leave_no_artifacts(tmp_path, rows, interval):
    with pytest.raises(ValueError):
        export_report(rows, metric="Time", interval=interval, output=tmp_path / "out")
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "data",
    [
        "label,value,value\na,1,2",
        "label,value\na,1,2",
        "label,value\na,nan",
        "label,value\na,1e-400",
        "label,value\na,9007199254740993",
        "label,value,lower\na,1,0",
        "label,value\n",
        'label,value\n"a,1',
    ],
)
def test_invalid_csv(tmp_path, data):
    path = tmp_path / "input.csv"
    path.write_text(data, encoding="utf-8")
    with pytest.raises(ValueError):
        export_report(path, metric="Time", output=tmp_path / "out")


def test_missing_extra_keeps_base_export_available(tmp_path: Path) -> None:
    # This also exercises lazy import in environments that have the optional extra.
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-c",
            """
import sys
sys.modules["matplotlib"] = None
from effode.reporting import Measurement, export_report
rows = [Measurement("one", 1)]
export_report(rows, metric="Time", output="table")
try:
    export_report(rows, metric="Time", output="mixed", formats=["tex", "pdf"])
except ValueError as exc:
    assert "effode[figures]" in str(exc)
else:
    raise AssertionError("Missing plotting dependency was ignored")
""",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert {p.name for p in tmp_path.iterdir()} == {"table"}


def test_complete_report(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    manifest = export_report(
        [Measurement("A", 1), Measurement("B", 2)],
        metric="Latency",
        unit="ms",
        output=tmp_path / "out",
        formats=["tex", "pdf", "svg", "png"],
    )
    data = json.loads(manifest.read_text("utf-8"))
    assert data["versions"]["matplotlib"]
    assert set(data["artifacts_sha256"]) == {
        "table.tex",
        "figure.pdf",
        "figure.svg",
        "figure.png",
    }
    for name, digest in data["artifacts_sha256"].items():
        assert (
            hashlib.sha256((manifest.parent / name).read_bytes()).hexdigest() == digest
        )
