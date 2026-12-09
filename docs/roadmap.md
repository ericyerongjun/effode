# Development roadmap

The [README](../README.md) lists working interfaces. The milestones below are proposed. Progress depends on reproducible evidence and available maintainers.

## Research pipeline

1. **Portable experiments.** Bind a method recipe to a workload, resolve immutable versions, preserve per-trial evidence, and recover interrupted runs. Verify relocation across storage roots.
2. **Agent research.** Add trajectory selection and protected references. Prioritize ToolACE ingestion, parity with a pinned BFCL evaluator, and a stateful retail benchmark. Track loading, execution, and scoring support independently.
3. **Cross-domain validation.** Exercise the same contracts on a systems workload before stabilizing them. Preserve compiler settings, hardware, repetitions, and measurement boundaries.
4. **Discovery and remote execution.** Search metadata without cloning upstream repositories. Retrieve selected assets only where they are needed. Support lab-managed workers with explicit isolation, budgets, and access controls.
5. **Paper reproduction.** Convert cited claims into ordinary recipes. Preserve untouched author runs, test implementation behavior, score raw evidence independently, and quantify consequential deviations. Document assumptions for reconstructions without author code. Follow the [verification protocol](reproduction.md).

## Release criteria

Keep installation independent of GPU toolchains and hosted services. Version protocol changes separately from package releases. Before declaring a public interface stable, test upgrades, document compatibility limits, and provide migration guidance. Require a maintainer, pinned evidence, and a stated scope before labeling an integration verified.

## Collaborators

The most useful early contributions are feedback on the method contract, independent checks of metric semantics, storage testing on shared clusters, and maintainers for individual datasets and evaluators. See [Contributing](../CONTRIBUTING.md).
