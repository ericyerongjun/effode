# Run a method and reuse its results

Import `Task`, `run`, `prepare`, `predict`, and `evaluate` from `effode`. The unit of work is one selected task. The method receives its input. The scorer receives the prediction and reference. A paper, model SDK, and baseline are all optional.

## Choose where to start

| What you have | Call | What you get |
| --- | --- | --- |
| A method and an iterable of tasks | `run(tasks, method, *, output=None, source=None, storage=None)` | A directory containing the selection and predictions |
| Tasks to share across methods | `prepare(tasks, *, output=None, source=None, storage=None)` | The same directory layout, ready for prediction |
| Another method to run on that selection | `predict(directory, method, *, output=None)` | A new prediction file |
| Saved predictions from any system | `evaluate(directory, scorer=exact_match, *, label, predictions=None, scores=None)` | One [Measurement](reporting.md#python-interface) for the condition |

For the shortest path, pass the directory returned by `run` to `evaluate`. Collect the returned measurements in a list and pass it to `effode.reporting.export_report`. A new scorer, table, or figure can reuse the saved outputs.

## Select the workload

Construct `Task(id, input, reference=None)` from [records](data.md), or use [ToolACE first turns](toolace.md) directly. Supply unique, nonblank string IDs. Inputs and references must round-trip through JSON. Put only method-visible fields in the input. The reference can include structured evidence needed by a custom scorer.

Filter or slice the iterable before preparation. The saved selection fixes the population for every method. Use `source` to record the dataset revision, split, filters, and sampling rule. Preserve method settings, environment, seeds, and scorer revision alongside the results. Effode cannot infer these from a callable.

By default, preparation creates a private directory under the configured [results root](storage.md). Pass `output` for a specific new directory. `effode prepare FILE --project NAME` saves that directory under the named project's runs folder when `output` is omitted. A prepared selection contains three files.

| File | Contents |
| --- | --- |
| `inputs.jsonl` | One `id` and `input` per line, in selection order |
| `references.jsonl` | Matching `id` and `reference` for evaluation |
| `tasks.json` | Written last with schema version, count, supplied source, and effode version |

Keep the selection intact. Share only `inputs.jsonl` with inference workers. Local callables and commands run with your permissions. Separating fields does not isolate files, credentials, or processes. Use a separate environment for unfamiliar code.

## Connect the method

- A Python callable receives each decoded `input` in order and returns a JSON prediction. It can own a model, client, or agent loop across calls.
- An argument list launches one trusted executable for the entire batch. It reads `inputs.jsonl` on standard input and writes UTF-8 JSON lines with `id` and `prediction` on standard output. Write diagnostics to standard error. Compiled programs and external inference engines can use this interface.
- An existing runner can read the public file and produce the same prediction records independently. Supply that path to `evaluate` and skip prediction entirely.

The default destination is `predictions.jsonl` inside the prepared directory. Choose a different `output` file for each additional method or trial. Explicit prediction and score paths are relative to the working directory unless absolute.

## Score and report

Omit `scorer` for literal, case-sensitive text equality. Supply a callable taking `(prediction, reference)` for other protocols. Return a Boolean or finite number. Each task contributes equally to the arithmetic mean. Use `label` for the method or condition. Set `scores` to a new JSONL path to keep each `id` and `score` for analysis, including [paired binary comparisons](evaluation.md).

Evaluation requires exactly one prediction per selected ID. Ordered predictions stream with an ID set in memory. Out-of-order predictions are buffered until matched. Matching IDs cannot establish that different selections, budgets, or protocols are comparable.

This reducer supports per-task means. For corpus metrics, interactive grading, or benchmark-specific aggregation, use the upstream evaluator on the evidence it requires. Label literal agreement and custom scores accordingly. Never silently exclude failed attempts.

## Command line

```text
effode prepare FILE [--member MEMBER] [--id-field FIELD] [--input-field FIELD]
    [--reference-field FIELD] [--output DIRECTORY] [--source TEXT]
effode predict [--output FILE] DIRECTORY -- EXECUTABLE [ARG ...]
effode evaluate DIRECTORY --label NAME [--metric METRIC] [--predictions FILE] [--scores FILE]
```

Preparation reads top-level fields named `id`, `input`, and `reference` by default. Use Python for nested projections or filtering. Put effode options before the directory for `predict`. The command runs once without shell expansion. Evaluation prints a CSV header and one measurement suitable for [reporting](reporting.md). The default metric is literal text agreement. See the [data-agent interfaces](data-agent.md) for field-specific grading. Each command accepts `--json` for machine-readable output.

For a table or figure, save the standard output of `effode evaluate` as CSV by omitting `--json`. Check that evaluation succeeded, then pass the CSV to `effode report`. When combining conditions, keep one header and use the same metric, units and protocol.

## Interrupted runs

An absent or unreadable `tasks.json` means preparation did not complete. Prediction and score writers leave unfinished work under `.partial.jsonl`. They publish the final name using a hard link in the same directory, so choose storage that supports hard links. Inspect partial evidence before retrying with a new filename. A completed selection can be reused even if prediction failed. Automatic retries and checkpoint recovery are planned.
