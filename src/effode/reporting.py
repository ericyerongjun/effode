"""Export tables and figures from the same ordered, measured results."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import tempfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from importlib.metadata import version
from pathlib import Path

_FORMATS = frozenset({"tex", "pdf", "svg", "png"})


def _label(text: str, field: str) -> str:
    if not isinstance(text, str) or not text.strip() or not text.isprintable():
        raise ValueError(f"{field} must be nonempty, printable, single-line text")
    return text.strip()


def _number(value: float, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a finite number")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{field} is outside the supported numeric range") from exc
    if not math.isfinite(result) or result != value:
        raise ValueError(f"{field} must be finite and representable as a float")
    return result


@dataclass(frozen=True, slots=True)
class Measurement:
    """One estimate and optional absolute interval endpoints in the same unit."""

    label: str
    value: float
    lower: float | None = None
    upper: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "label", _label(self.label, "label"))
        object.__setattr__(self, "value", _number(self.value, "value"))
        if self.lower is None and self.upper is None:
            return
        if self.lower is None or self.upper is None:
            raise ValueError("Supply both lower and upper endpoints")
        object.__setattr__(self, "lower", _number(self.lower, "lower"))
        object.__setattr__(self, "upper", _number(self.upper, "upper"))
        if not self.lower <= self.value <= self.upper:
            raise ValueError("Interval endpoints must satisfy lower <= value <= upper")


def _csv_number(text: str) -> float:
    # Do not silently print a different measurement after binary conversion.
    try:
        supplied = Decimal(text)
        value = float(supplied)
    except (InvalidOperation, ValueError, OverflowError) as exc:
        raise ValueError("Expected a finite decimal measurement") from exc
    if not math.isfinite(value) or Decimal(str(value)) != supplied:
        raise ValueError("Measurement must round-trip through a finite float")
    return value


def _read_csv(raw: bytes) -> tuple[Measurement, ...]:
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    rows = []
    try:
        header = next(reader, [])
        names = set(header)
        basic = {"label", "value"}
        if len(names) != len(header) or names not in (
            basic,
            basic | {"lower", "upper"},
        ):
            raise ValueError(
                "Expected CSV columns label,value and optionally lower,upper"
            )
        for fields in reader:
            if not fields:
                continue
            if len(fields) != len(header):
                raise ValueError(
                    f"Wrong number of fields on CSV line {reader.line_num}"
                )
            item = dict(zip(header, fields, strict=True))
            try:
                rows.append(
                    Measurement(
                        item["label"],
                        _csv_number(item["value"]),
                        _csv_number(item["lower"]) if "lower" in item else None,
                        _csv_number(item["upper"]) if "upper" in item else None,
                    )
                )
            except ValueError as exc:
                raise ValueError(f"Invalid CSV line {reader.line_num}: {exc}") from exc
    except csv.Error as exc:
        raise ValueError(f"Malformed CSV near line {reader.line_num}") from exc
    return tuple(rows)


_TEX = str.maketrans(
    {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        "<": r"\textless{}",
        ">": r"\textgreater{}",
        "|": r"\textbar{}",
    }
)


def _table(
    rows: tuple[Measurement, ...], metric: str, unit: str | None, interval: str | None
) -> str:
    heading = f"{metric} ({unit})" if unit else metric
    columns = ["Label", heading.translate(_TEX)]
    if interval:
        columns.append(interval.translate(_TEX))
    lines = [
        r"\begin{tabular}{" + ("lrr" if interval else "lr") + "}",
        r"\hline",
        " & ".join(columns) + r" \\",
        r"\hline",
    ]
    for row in rows:
        # A leading '[' after a LaTeX row break otherwise starts a spacing option.
        cells = [
            "{" + row.label.translate(_TEX) + "}",
            str(row.value).removesuffix(".0"),
        ]
        if row.lower is not None and row.upper is not None:
            lo = str(row.lower).removesuffix(".0")
            hi = str(row.upper).removesuffix(".0")
            cells.append(f"[{lo}, {hi}]")
        lines.append(" & ".join(cells) + r" \\")
    return "\n".join([*lines, r"\hline", r"\end{tabular}", ""])


def _publish(staging: Path, output: Path, names: list[str]) -> None:
    # Claim a new directory exclusively. The manifest arrives last and marks
    # completion, including on filesystems where renaming over a directory is unsafe.
    output.mkdir()
    written: list[Path] = []
    try:
        for name in names:
            target = output / name
            (staging / name).rename(target)
            written.append(target)
    except OSError:
        for target in written:
            target.unlink(missing_ok=True)
        output.rmdir()
        raise


def export_report(
    measurements: Iterable[Measurement] | str | os.PathLike[str],
    *,
    metric: str,
    output: str | os.PathLike[str],
    unit: str | None = None,
    interval: str | None = None,
    formats: Iterable[str] = ("tex",),
    source: str | None = None,
) -> Path:
    """Write a new directory of artifacts and return the path to its manifest.

    Accept ordered measurements or a UTF-8 CSV path. All rows describe one
    metric. Supply an interval description exactly when every row has bounds.
    No aggregation, ranking, unit conversion, or statistical inference is applied.
    """
    metric = _label(metric, "metric")
    unit = _label(unit, "unit") if unit is not None else None
    interval = _label(interval, "interval") if interval is not None else None
    source = _label(source, "source") if source is not None else None
    selected = (formats,) if isinstance(formats, str) else tuple(dict.fromkeys(formats))
    if not selected or not set(selected) <= _FORMATS:
        raise ValueError("Choose at least one report format from tex, pdf, svg, png")

    csv_digest = None
    if isinstance(measurements, (str, os.PathLike)):
        raw = Path(measurements).read_bytes()
        rows = _read_csv(raw)
        csv_digest = hashlib.sha256(raw).hexdigest()
    else:
        rows = tuple(measurements)
    if not rows or any(not isinstance(row, Measurement) for row in rows):
        raise ValueError("Supply at least one row and use Measurement for every row")
    if len({row.label for row in rows}) != len(rows):
        raise ValueError("Measurement labels must be unique")
    if any((row.lower is not None) != (interval is not None) for row in rows):
        raise ValueError(
            "Supply bounds for every row and describe the interval, or omit both"
        )

    destination = Path(output).absolute()
    if destination.exists():
        raise FileExistsError(f"Choose a new report directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".effode-") as temp:
        staging = Path(temp)
        hashes: dict[str, str] = {}
        versions = {"effode": version("effode")}
        for fmt in selected:
            if fmt == "tex":
                path = staging / "table.tex"
                path.write_text(
                    _table(rows, metric, unit, interval), encoding="utf-8", newline="\n"
                )
            else:
                from ._plot import render_figure

                path = staging / f"figure.{fmt}"
                render_figure(
                    rows, metric=metric, unit=unit, interval=interval, destination=path
                )
                versions["matplotlib"] = version("matplotlib")
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()

        manifest = {
            "schema_version": 1,
            "metric": metric,
            "unit": unit,
            "interval": interval,
            "source": source,
            "input_csv_sha256": csv_digest,
            "measurements": [asdict(row) for row in rows],
            "versions": versions,
            "artifacts_sha256": hashes,
        }
        name = "report.json"
        (staging / name).write_text(
            json.dumps(manifest, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        _publish(staging, destination, [*hashes, name])
    return destination / name
