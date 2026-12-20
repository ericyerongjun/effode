# Development roadmap

The test for a new component is whether it removes recurring work from a researcher’s next experiment. The [guide index](index.md) lists what works today. The [workflow](workflow.md) explains how the proposed components fit together.

The [local experiment workflow](experiments.md) now connects a Python callable, an executable, or saved predictions to scoring and reporting. [Data readers](data.md) support Hub revisions, local files, and archives. [ToolACE](toolace.md) is the first task extraction.

The optional [MCP server](mcp.md) connects paper reading, local Zotero records, measured results and editable Word and PowerPoint drafts. Scientific interpretation and verification still need researcher review.

The [baseline runner](baselines.md) schedules approved offline prediction trials on one Linux or macOS host. It needs prepared inputs and installed Linux images. Distributed scheduling, automatic environment construction and general paper verification remain open.

[Brainstorm and verify](brainstorm.md) structures a research discussion and runs small local checks. Optional DeepSeek review needs `DEEPSEEK_API_KEY`. These commands do not replace experiment execution or published-claim reproduction.

The [paper vault](papers.md) discovers arXiv and Hugging Face papers and keeps metadata, PDFs, and notes in private storage. A named project keeps its own vault, prepared experiments, and baseline runs. The [localhost bench](ui.md) calls the same Python APIs as the CLI.

## Current architecture

Effode is one package with two streams that call the same Python modules.

- The coding-agent stream uses the CLI, the shared skill, and optional MCP.
- The localhost bench serves one named project on loopback. It does not replace the planning interview or launch a baseline.
- A named project keeps its paper vault, prepared experiments, and baseline runs in private storage outside the research Git checkout.
- Ordinary experiments use `prepare`, `predict`, and `evaluate`. Isolated baseline trials still need an explicit approval before launch.
- Paper discovery, brainstorming, and local verification work without `DEEPSEEK_API_KEY`. The base install still depends only on `jsonschema`.

Catalog retrieval and report export remain CLI commands. The bench can search the installed catalog and keep the project vault, including notes, collections, tags, and explanations. `research-papers` and `matopt` stay separate repositories until those workflows are no longer needed as references.

## Next milestones

1. **Extend official evaluation.** Build on [BFCL file exchange](bfcl.md) with isolated evaluator workers. Check each additional category and parser against upstream evidence before claiming support.
2. **Expand data and method adapters.** Preserve trajectories and attachments, add reusable subset selection, and support batched methods. Let researchers choose hosted models or local inference through vLLM, SGLang, and Transformers without changing evaluation.
3. **Run experiments reliably.** Record effective settings, seeds, tool versions, hardware, failures, and resource use. Support repeated trials, ablations, parameter sweeps, checkpointing, and recovery on shared Linux workers. Make model providers and local inference engines interchangeable where their capabilities match.
4. **Evaluate and analyze.** Support corpus metrics and interactive grading. Preserve per-task evidence, exclusions, and diagnostics. Add error analysis, uncertainty estimates, and comparisons when the design supports them.
5. **Regenerate paper and engineering artifacts.** Extend the current tables and point plots to learning curves, ablation tables, trade-offs, scaling plots, and regression reports. Link every displayed value to its run and transformation. Changing a figure style should never rerun an experiment.
6. **Reuse related work.** Search datasets, benchmarks, papers, and methods without cloning entire collections. Run reviewed baselines under the same protocol as a proposed method. Add optional PDF-driven [claim verification](reproduction.md) through the shared pipeline.

These milestones can advance independently. Use the [research catalog](catalog.md) to propose integrations and identify their access or execution requirements.

## Domain checks

Use ToolACE to test trajectory extraction, BFCL to check upstream scoring, and a pinned interactive retail benchmark to test stateful execution. Test a systems workload before stabilizing shared interfaces. It must retain workload distribution, compiler options, hardware, warmups, repetitions, timing boundaries, and correctness checks without requiring a model.

## Release criteria

Keep the base install independent of GPU, plotting, and hosted services. Test each optional integration separately. Validate installation and upgrades, document compatibility limits, and preserve previous results when a protocol changes. Publish tested versions, evidence, and a maintenance contact before labeling an integration verified.
