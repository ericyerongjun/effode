# Development roadmap

The test for a new component is whether it removes recurring work from a researcher’s next experiment. The [README](../README.md) lists what works today. The [workflow](workflow.md) explains how the proposed components fit together.

## Next milestones

1. **Connect a researcher’s method.** Accept a Python callable, a command, or saved outputs. Pass only declared inputs, preserve task IDs, and return results that evaluation and reporting can consume. The first full workflow should run without a baseline or paper.
2. **Prepare data and workloads.** Read pinned Hub revisions, local files, and archives. Select, cache, and replay task-specific subsets. Keep protected references separate. Start with agent trajectories and tool-use tasks.
3. **Run experiments reliably.** Record effective settings, seeds, tool versions, hardware, failures, and resource use. Support repeated trials, ablations, parameter sweeps, checkpointing, and recovery on shared Linux workers. Make model providers and local inference engines interchangeable where their capabilities match.
4. **Evaluate and analyze.** Connect official scorers and custom metrics. Preserve per-task evidence, exclusions, and diagnostics. Add error analysis, uncertainty estimates, and comparisons when the design supports them.
5. **Regenerate paper and engineering artifacts.** Extend the current tables and point plots to learning curves, ablation tables, trade-offs, scaling plots, and regression reports. Link every displayed value to its run and transformation. Changing a figure style should never rerun an experiment.
6. **Reuse related work.** Search datasets, benchmarks, papers, and methods without cloning entire collections. Run reviewed baselines under the same protocol as a proposed method. Add optional PDF-driven [claim verification](reproduction.md) through the shared pipeline.

These milestones can advance independently. In particular, a reporting contributor can support new outputs from saved measurements before the experiment runner exists.

## Domain checks

Use ToolACE to test trajectory extraction, BFCL to check upstream scoring, and a pinned interactive retail benchmark to test stateful execution. Test a systems workload before stabilizing shared interfaces. It must retain workload distribution, compiler options, hardware, warmups, repetitions, timing boundaries, and correctness checks without requiring a model.

## Release criteria

Keep the base install independent of GPU, plotting, and hosted services. Test each optional integration separately. Validate installation and upgrades, document compatibility limits, and preserve previous results when a protocol changes. Publish tested versions, evidence, and a maintenance contact before labeling an integration verified.
