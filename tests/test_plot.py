"""Check rendered formats and plotting semantics without golden image files."""

import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

from effode._plot import render_figure
from effode.reporting import Measurement


def test_missing_optional_dependency(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    with pytest.raises(ValueError, match=r"effode\[figures\]"):
        render_figure(
            (Measurement("A", 1),),
            metric="Time",
            unit="s",
            interval=None,
            destination=tmp_path / "figure.pdf",
        )


@pytest.mark.parametrize("fmt", ["pdf", "svg", "png"])
def test_headless_output_preserves_caller_settings(tmp_path: Path, fmt: str) -> None:
    mpl = pytest.importorskip("matplotlib")
    path = tmp_path / f"chart.{fmt}"
    # Deliberately conflict with a paper plot, including literal dollar signs.
    with mpl.rc_context(
        {
            "text.usetex": True,
            "savefig.transparent": True,
            "lines.linestyle": "None",
            "ytick.labelleft": False,
        }
    ):
        render_figure(
            (Measurement("$A_B$", -2.5), Measurement("Z", -2.5)),
            metric="Change",
            unit="%",
            interval=None,
            destination=path,
        )
        assert mpl.rcParams["text.usetex"]
        assert mpl.rcParams["savefig.transparent"]
        assert mpl.rcParams["lines.linestyle"].lower() == "none"
        assert not mpl.rcParams["ytick.labelleft"]
    if fmt == "svg":
        svg = ElementTree.parse(path).getroot()
        assert svg.findtext("{*}title") == "Change (%)"
        assert svg.find(".//{*}path") is not None
    elif fmt == "pdf":
        pdf = path.read_bytes()
        assert pdf.startswith(b"%PDF-")
        assert b"/FontFile2" in pdf
    else:
        assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_interval_geometry_and_literal_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mpl = pytest.importorskip("matplotlib")
    from matplotlib.figure import Figure

    captured = []
    monkeypatch.setattr(
        Figure, "savefig", lambda self, *args, **kwargs: captured.append(self)
    )
    rows = (Measurement("Z", -0.123456789123, -1, 0.25), Measurement("$A_B$", 0, 0, 1))
    with mpl.rc_context({"lines.linestyle": "None", "ytick.labelleft": False}):
        render_figure(
            rows,
            metric="Delta",
            unit=None,
            interval="observed range",
            destination=tmp_path / "figure.png",
        )
    axis = captured[0].axes[0]
    assert axis.yaxis_inverted()
    assert [label.get_text() for label in axis.get_yticklabels()] == ["Z", "$A_B$"]
    assert all(not label.get_parse_math() for label in axis.get_yticklabels())
    assert axis.get_xlabel() == "Whiskers show observed range"
    assert [text.get_text() for text in axis.texts] == ["-0.123456789123", "0"]
    assert list(axis.lines[0].get_xdata()) == [-1, 0.25]
    assert axis.lines[0].get_linestyle().lower() != "none"
    assert list(axis.lines[2].get_xdata()) == [0, 1]


def test_unresolvable_numeric_span_is_rejected(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    with pytest.raises(ValueError, match="Rescale"):
        render_figure(
            (Measurement("A", 1e-310), Measurement("B", 2e-310)),
            metric="Loss",
            unit=None,
            interval=None,
            destination=tmp_path / "chart.svg",
        )


def test_missing_glyph_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("matplotlib")
    import warnings

    from matplotlib.figure import Figure

    def missing(*args, **kwargs):
        warnings.warn("Glyph 12345 missing from font(s) DejaVu Sans.", stacklevel=2)

    monkeypatch.setattr(Figure, "savefig", missing)
    with pytest.raises(ValueError, match="font"):
        render_figure(
            (Measurement("A", 1),),
            metric="Loss",
            unit=None,
            interval=None,
            destination=tmp_path / "chart.svg",
        )
