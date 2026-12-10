# Tables and figures from measured results

Use reporting on its own with existing results from any experiment. A single export produces consistent artifacts for one metric across named conditions. It works without an effode run, a baseline, or a paper.

## Command line

```text
effode report FILE --metric NAME --output DIRECTORY
    [--unit UNIT] [--interval DESCRIPTION] [--source REFERENCE]
    [--format {tex,pdf,svg,png}] ... [--json]
```

Supply a new output directory, including under your configured results root if desired. Relative paths use the current directory. Existing directories are never overwritten. The command prints the manifest path. With `--json`, it returns an object with a `manifest` field.

The default format is `tex`. Repeat `--format` for every desired output, including `tex` when requesting both a figure and table. Figure formats need the optional [figures extra](index.md#optional-components). Table generation requires only the base package.

## Input contract

Use a UTF-8 CSV with one header row. Supply exactly the following columns, in any order.

| Column | Meaning |
| --- | --- |
| `label` | Unique condition name, displayed in file order |
| `value` | Finite numeric measurement in the declared unit |
| `lower`, `upper` | Optional absolute endpoints, supplied together for every row and containing the measurement |

Use `--metric` for the measured quantity and `--unit` for its unit. A unit label never rescales a value. If bounds are present, describe their meaning with `--interval`. State the level and calculation method when reporting uncertainty. Effode preserves supplied values and ordering. It does not infer uncertainty, rank methods, select observations, or test significance.

Names are literal printable single-line text with surrounding whitespace removed. Numeric inputs use finite Python floats. CSV numbers that would change decimal value when printed back are rejected. Trailing decimal zeros are not preserved. Keep the original file when formatting or additional precision matters.

## Python interface

Import `Measurement` and `export_report` from `effode.reporting`.

- `Measurement(label, value, lower=None, upper=None)` represents one row.
- `export_report(measurements, *, metric, output, unit=None, interval=None, formats=("tex",), source=None)` accepts an iterable of measurements or a CSV path. It returns the path to the completed manifest.

Use `source` to retain a run identifier, workload revision, or other provenance reference. Avoid confidential text in labels and source notes. Check that conditions use compatible units and protocols before plotting.

## Output contract

| File | Contents |
| --- | --- |
| `table.tex` | UTF-8 LaTeX tabular fragment with escaped labels. Include it in a document and supply the surrounding caption and placement. |
| `figure.pdf` | Vector point plot with embedded font support for print |
| `figure.svg` | Vector point plot with outlined glyphs for portable display |
| `figure.png` | 300 dpi raster plot for reports and presentations |
| `report.json` | Ordered measurements, units, interval description, optional source, exporter versions, and output filenames |

Manifest version 2 lists output filenames in `artifacts`. For older version 1 reports, read the keys of `artifacts_sha256` instead. New reports omit input and output checksums. Supply a run ID or dataset revision through `source` when needed.

The manifest is written last. Treat an output directory without it as incomplete. Review the plot, table width, labels, and interpretation before publication. Use a Unicode-capable TeX engine and fonts for non-ASCII labels. Rendering can vary across font and software versions.

Matplotlib loads only for figures. On shared servers, configure its writable cache with `MPLCONFIGDIR` before import if needed. Render concurrently in separate processes because Matplotlib settings are process-wide. If a glyph or numeric range cannot be displayed, adjust the label or rescale the data and unit consistently. Table export remains available independently.
