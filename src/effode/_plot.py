"""Optional point plots for a single metric measured across named conditions."""

from __future__ import annotations

import math
import warnings
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .reporting import Measurement


def render_figure(
    rows: tuple[Measurement, ...],
    *,
    metric: str,
    unit: str | None,
    interval: str | None,
    destination: Path,
) -> None:
    """Draw validated measurements in input order without using pyplot or TeX."""
    fmt = destination.suffix.lower().lstrip(".")
    if fmt not in {"pdf", "svg", "png"}:
        raise ValueError("Figure output must be a PDF, SVG, or PNG")
    try:
        from matplotlib import rc_context
        from matplotlib.figure import Figure
        from matplotlib.style import context as style_context
        from matplotlib.ticker import MaxNLocator
    except ImportError as exc:
        raise ValueError(
            "Install effode[figures] to export PDF, SVG, or PNG figures"
        ) from exc

    title = f"{metric} ({unit})" if unit else metric
    low = min(r.lower if r.lower is not None else r.value for r in rows)
    high = max(r.upper if r.upper is not None else r.value for r in rows)
    scale_error = "The figure cannot resolve this numeric range. Rescale the metric or export the table."
    if not math.isfinite(high - low):
        raise ValueError(scale_error)
    # Preserve literal user labels, even if the caller normally enables TeX.
    # Embed TrueType in PDF and outline SVG text for portable rendering.
    metadata: dict[str, str | None] = {"Creator": "effode", "Title": title}
    if fmt == "pdf":
        metadata["CreationDate"] = None
    elif fmt == "svg":
        metadata["Date"] = None

    ink, accent = "#152c3c", "#006b75"
    with (
        style_context("default"),
        rc_context(
            {
                "text.usetex": False,
                "text.parse_math": False,
                "font.family": "DejaVu Sans",
                "pdf.fonttype": 42,
                "svg.fonttype": "path",
                "svg.hashsalt": "effode",
            }
        ),
        warnings.catch_warnings(),
    ):
        warnings.filterwarnings("error", message=r"Glyph .* missing from font")
        height = max(0.85, len(rows) * 0.35)
        # Keep the plotting area fixed in physical units. Tight export expands
        # the page for long labels instead of shrinking the data or clipping text.
        figure = Figure(figsize=(3.8, height), facecolor="white")
        axis = figure.add_axes((0.0, 0.0, 1.0, 1.0), facecolor="white")
        axis.set_title(title, loc="left", pad=12, size=12, weight="bold", color=ink)
        if interval:
            axis.set_xlabel(f"Whiskers show {interval}", labelpad=9, size=9, color=ink)
        axis.set_yticks(range(len(rows)), [row.label for row in rows])
        axis.set_ylim(len(rows) - 0.5, -0.5)
        axis.xaxis.set_major_locator(MaxNLocator(nbins=5))
        axis.tick_params(axis="y", length=0, pad=9, labelsize=10, colors=ink)
        axis.tick_params(axis="x", length=0, pad=6, labelsize=9, colors=ink)
        axis.spines[:].set_visible(False)
        axis.grid(False)
        axis.set_axisbelow(True)
        axis.grid(axis="x", color="#d6dfe3", linewidth=0.65)
        axis.margins(x=0.07)

        for index, row in enumerate(rows):
            if row.lower is not None and row.upper is not None:
                axis.plot(
                    [row.lower, row.upper],
                    [index, index],
                    color=accent,
                    linewidth=1.5,
                    marker="|",
                    markersize=7,
                )
            axis.plot(row.value, index, marker="o", color=accent, markersize=6)
            axis.text(
                1.04,
                index,
                repr(row.value).removesuffix(".0"),
                transform=axis.get_yaxis_transform(),
                va="center",
                ha="left",
                size=10,
                color=ink,
            )
        # Matplotlib can silently replace an almost singular data range with
        # a default span, making distinct observations appear identical.
        left, right = axis.get_xlim()
        if high > low and right - left > 2 * (high - low):
            raise ValueError(scale_error)
        try:
            figure.savefig(
                destination,
                format=fmt,
                dpi=300,
                bbox_inches="tight",
                pad_inches=0.15,
                facecolor="white",
                metadata=metadata,
            )
        except UserWarning as exc:
            raise ValueError(
                "The figure font cannot display a label. Use supported characters "
                "or export the table instead."
            ) from exc
