# Build the method. Reuse the surrounding work.

The researcher owns the research question, the proposed method, the experimental decisions, and the interpretation. Effode should make the remaining work repeatable across projects. The simplest integration should require only the code or results the researcher already has.

This is the project design. Use the [local experiment interface](experiments.md) to run a method today. See [available components](../README.md) for current support.

## Design around the iteration loop

| Stage | Researcher supplies | Effode should handle |
| --- | --- | --- |
| Define the experiment | Hypothesis, task, controls, constraints, and success criteria | Resolve compatible components and expose consequential missing choices |
| Prepare inputs | Dataset or workload selection | Discover, load, filter, cache, and identify inputs. Protect held-out references. |
| Implement the idea | A callable, executable, service, or existing outputs | Adapt inputs and collect typed observations without taking ownership of the method |
| Run and iterate | Variants, budgets, and hardware constraints | Batching, scheduling, logging, retries, checkpoints, resource accounting, and recovery |
| Evaluate | Metric definitions and any custom logic | Run scorers, validate coverage, aggregate trials, and retain failure details |
| Analyze | Questions about behavior or trade-offs | Slice results, compare ablations, identify regressions, and quantify uncertainty under a stated design |
| Communicate | Intended audience, units, and presentation choices | Generate consistent figures, tables, and supporting measurements for papers and engineering reports |
| Reuse | Selected artifacts and permissions | Preserve provenance, regenerate outputs, and share only authorized resources |

Researchers should be able to enter and leave at every stage. A group with a working runner can use data and evaluation independently. An engineer with timing measurements can go straight to reporting. A researcher who needs a published comparator can add a baseline alongside their own method.

## Keep the integration small

- **Existing Python code.** Accept a callable through a thin adapter. Leave the algorithm, state, and domain-specific logic in the research project.
- **Compiled or external methods.** Exchange inputs and observations through explicit file or service interfaces. C, C++, CUDA, and other languages should not require a Python rewrite.
- **Existing results.** Accept saved measurements without requiring a managed run. Record which context is supplied and which remains unknown.
- **Agent research.** Separate the proposed agent from the model connection, tools, task environment, and evaluator. Keep these optional for other domains.
- **Published work.** Use the same execution and scoring components to check an existing method. Only this path needs the additional [reproduction protocol](reproduction.md).

## Avoid rerunning unrelated work

A change to the proposed method usually requires new observations. A change to an evaluator can reuse raw observations if they contain the necessary evidence. A change to a figure should only regenerate presentation files. Record inputs and transformations at each boundary so the system can tell which work is still valid.

For papers, retain the link between each figure or table and the underlying measurements. For engineering work, preserve workload, environment, hardware, and timing boundaries with performance results. Report unsupported conclusions and missing evidence explicitly. Researchers retain final responsibility for scientific interpretation and publication.
