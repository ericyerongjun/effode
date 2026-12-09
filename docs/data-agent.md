# Connect a data agent

The [standard installation](../README.md#install) includes both task adapters. The SemEval scorer uses the optional `databench` extra.

For data-agent research, start with `effode catalog list --topic data-agent`. Use `effode catalog list --related-to dabench --json` to see implementations linked to InfiAgent-DABench. Its suggested download includes the questions, labels, and one table. Select `--table test_ave.csv` when preparing that subset.

Keep your model, tools, prompts, and agent loop in your project. Supply a callable with the signature `method(request, files, scratch)`. It receives the public request dictionary, a mapping of logical filenames to local paths, and an empty temporary directory for this task. Return a JSON-compatible answer. For InfiAgent-DABench, return the requested formatted text.

| Starting point | Interface | What effode handles |
| --- | --- | --- |
| Try a method on CSV questions | `effode.data_agent.run_dabench(method, *, root=None, level=None, concept=None, table=None, limit=None, output=None, storage=None)` | Select tasks, bind files, run the method, and return the saved experiment directory |
| Compare variants on one selection | `dabench.temporary(...)` or `dabench.tasks(root, ...)` | Obtain tasks for [prepare and predict](experiments.md). Keep the temporary context open across variants. |
| Use your own workload | `effode.data_agent.with_workspace(method, root=..., storage=...)` | Adapt the callable for `effode.run` or `effode.predict`. Put a `files` mapping of logical names to relative paths in each task input. Other fields form the request. |
| Score saved DABench answers | `effode.evaluate(directory, dabench.question_correct, label=..., predictions=None, scores=None)` | Match IDs, score each question, and return a measurement for [tables and figures](reporting.md). Import `dabench` from `effode.data_agent`. |

**Disk use.** Omitting `root` in `run_dabench` fetches pinned metadata and only the selected CSVs. Use `limit` for a small first run. Without filters or a limit, the whole development selection runs. Downloads and per-task scratch live under [configured temporary storage](storage.md) and are removed on normal return or a Python exception. Copy intended artifacts out of scratch before returning. The prepared inputs, private references, and predictions stay under the results root or explicit output directory for rescoring. To run a new method later, bind the same table revision again.

**Local data.** Supplying `root` reuses your files without downloading or deleting them. Treat source files as read-only. The adapter passes only declared paths, but trusted Python code can access other files on the machine. Isolate generated code and expose only the permitted inputs. Never mount labels in a model worker.

## InfiAgent-DABench protocol

The [pinned dev release](https://huggingface.co/datasets/infiagent/DABench/tree/b455d578e30fee513abd79936cbdf7a6de026cb5) contains 257 questions. Check the [conflicting release terms](catalog.md#access-and-execution) before reuse. Local roots need `da-dev-questions.jsonl`, `da-dev-labels.jsonl`, and selected CSVs under `da-dev-tables/`. Filter by difficulty (`easy`, `medium`, `hard`), exact concept, or filename. Filters intersect. A limit takes the first matches in source order. Record the selection and any local modifications.

The request contains `question`, `constraints`, and `format`. The local metric checks all expected `@name[value]` answers, accepting literal matches or absolute numeric error below 0.000001. Extra keys are ignored and the last duplicate wins. We checked 775 nonempty diagnostic cases against the [upstream scoring logic](https://github.com/InfiAgent/InfiAgent/blob/3d6c4a70198e0a41fadf539f5b43c88b8c1a2d9c/examples/DA-Agent/eval_closed_form.py). Empty answers count as incorrect here. The [published workflow](https://proceedings.mlr.press/v235/hu24s.html) includes response reformatting. Report this local accuracy, denominator, and formatting policy separately from published scores.

For existing runners, prepare local files and score their saved `id` and `prediction` records through the CLI.

```text
effode dabench ROOT [--level LEVEL] [--concept CONCEPT] [--table FILE] [--limit N]
    [--source REVISION] [--output DIRECTORY]
effode evaluate DIRECTORY --metric dabench --label NAME [--predictions FILE] [--scores FILE]
```

For an external method, resolve each input's file paths relative to the dataset root. Keep answers, traces, costs, failures, and method settings in your own storage. Use the same selection and budget across methods. Change the scorer or presentation without repeating inference.

## SemEval DataBench protocol

Import `databench` from `effode.data_agent` for this separate Parquet benchmark. Pass native question rows to `databench.tasks(root, records, split=..., lite=False, table=None, answer_type=None)`. Use the [pinned release](https://huggingface.co/datasets/cardiffnlp/databench/tree/e75d53add267d2f9cfa32efd65ad77f0807adfad) with the `semeval` configuration and preserve source order within each table. The [Hub reader](data.md) accepts the repository ID, split, config, and `databench.REVISION`. Download only the chosen table files under the local root.

| Selection | File under `data/DATASET/` | Held-out field |
| --- | --- | --- |
| Full | `all.parquet` | `answer` |
| Lite | `sample.parquet` | `sample_answer` |

The method receives the question and a file named `table.parquet` through `with_workspace`. Choose your own Parquet reader. IDs distinguish splits and variants. Use the adapter's filters before slicing tasks so row positions stay stable.

For scoring, install the optional `databench` extra. Pass `databench.question_correct` to `effode.evaluate` or use `effode evaluate --metric databench`. This calls the [upstream typed comparator](https://github.com/jorses/databench_eval) for each answer. Effode requires one prediction per selected task and takes the mean. Report the split, variant, and selection with the score.

We checked the adapter against `databench-eval==4.0.1` on 20 training questions from `025_Data` across five answer types. Twelve references differed between full and Lite. All 120 diagnostic decisions and six aggregate values matched upstream. This checks scoring compatibility on one table.

```sh
python -m pip install "effode[databench] @ git+https://github.com/ericyerongjun/effode.git"
```

## Help improve data-agent support

Try one existing method and one controlled change. In [Discussions](https://github.com/ericyerongjun/effode/discussions), tell us which task you studied, where you needed extra code, and which missing tool or evaluator cost the most time. Include the branch commit and sanitized diagnostics. Keep private data and unpublished methods local. Target `data-agent` for field contributions.

For related work, see the [data-agent survey](https://arxiv.org/abs/2602.04261), [community paper index](https://github.com/SJTU-DMTai/Awesome-Data-Agent-Papers), [BIRD-Interact](https://github.com/bird-bench/BIRD-Interact) for interactive SQL, [Berkeley DataAgentBench](https://github.com/ucbepic/DataAgentBench) for multi-source questions, and [DiscoveryBench](https://github.com/allenai/discoverybench) for scientific analysis. These links are research resources.
