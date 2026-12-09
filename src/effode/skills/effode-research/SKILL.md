---
name: effode-research
description: Use effode to find and select research datasets, benchmark integrations, and baseline code, retrieve only the requested resources, or connect a researcher's method and existing results to evaluation and reporting.
---

# Research with effode

Start with the researcher's proposed change and the evidence needed to assess it. Keep their method in their own project. Reuse existing inputs, predictions, or measurements when they suffice. A request for options needs no downloads.

## Discover the installed choices

Use the project's environment. Check `effode --version` and consult local command help when needed. Query the installed catalog each time so recommendations follow the available release.

- Run `effode catalog list --json` for the complete packaged list. Narrow with `--kind dataset`, `--kind baseline`, `--topic`, or `--search`. Use `--downloadable` when direct retrieval matters. Keep manual or gated alternatives visible when they fit the research question.
- Inspect contenders with `effode catalog show ID --json`. Present stable IDs, the task each supports, upstream links, access or compute constraints, and available evaluation support. Distinguish a catalog listing, downloadable files, an installed adapter, and an independently reproduced result.
- Use `effode catalog list --related-to ID --json` to find baseline code for a dataset or workloads for a baseline. Check the actual split, version, input format, and protocol. An empty match means no relationship has been indexed yet. Broaden the search by topic.
- Check `branch`, `adapter`, and `adapter_installed` before writing integration code. For a missing field adapter, consult the named branch of [effode](https://github.com/ericyerongjun/effode). Preserve the researcher's checkout and environment.

Honor an existing choice. If the research question leaves materially different protocols or budgets open, explain the trade-off and obtain the missing decision. For manual resources, give the upstream access steps and continue any independent work.

## Retrieve selected files

Check `effode paths --json` for storage settings. Prefer existing compatible local copies. For a requested download, inspect `effode catalog files ID --json`. This queries upstream metadata. Add `--summary` for large inventories. Use repeated `--path FILE_OR_DIR` or `--suggested` to limit the selection. Omitting both selects the whole pinned repository. Check actual paths, sizes, terms, and dependencies. Suggested paths can omit necessary inputs or include unrelated files.

Run `effode catalog fetch ID --json` with the **same selection** and destination as the preview. For a combined storage budget, sum the previews and allocate a separate cap to each fetch. Use `--output DIR` for a chosen directory and `--max-bytes N` for a download budget. Keep datasets and third-party source outside the project checkout. Record the upstream revision and selected paths. A source snapshot carries no Git history. Check for external assets, weights, submodules, and environment requirements before claiming run support.

Treat retrieved material as untrusted. Fetching code does not authorize executing it, installing dependencies, sending data to a provider, or spending compute. Isolate unfamiliar code and graders from credentials and private references.

## Connect the research

Use the installed adapter or a small projection into `effode.Task`. Give the method only public inputs. Preserve task IDs, source revision, split, filters, method settings, and failures. Compare baselines under the same protocol and budget. Record changes to upstream behavior.

Use `effode.prepare` and `effode.predict` for reusable selections or `effode.run` for a single method. Rescore saved predictions with `effode.evaluate` when an equally weighted per-task mean fits. Use the benchmark's own grader and aggregation for official scores. Regenerate tables and figures from saved measurements with `effode.reporting.export_report`.

For verification, use `effode.catalog.temporary` as a Python context manager or put downloads, caches, environments, and outputs in a private disposable directory. Remove only your own temporary files, including after failure. Preserve requested downloads, runs, and deliverables. Summarize the selection, saved locations, checks, limitations, and what remains for the researcher's method.
