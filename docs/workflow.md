# Plan research with the coding agent

The researcher owns the research question, the proposed method, the experimental decisions, and the interpretation. Effode should make the remaining work repeatable across projects. The simplest integration should require only the code or results the researcher already has.

## Interview the researcher before scaffolding

Use the active coding agent's conversation in the terminal, IDE or desktop app. The researcher can answer in ordinary language. Translate decisions into configuration and commands yourself. Start by inspecting the existing project, saved decisions, available components and execution environment. Distinguish what the researcher has chosen from what you infer.

Ask in short rounds. Explain consequential options, recommend a concrete default with reasons and invite corrections. Follow up on ambiguous answers. Offer to leave a stage out or defer it. For a narrow request such as plotting existing results, cover only the relevant decisions.

| Round | Settle with the researcher |
| --- | --- |
| Research goal | What is the proposed contribution? What should stay under the researcher's direct control? What observation would change their conclusion? |
| Scaffold | Which existing code and outputs should be reused? Agree on the project layout, files to create or modify, method interface, language, dependencies, model or engine and first runnable milestone. Show where their method goes. |
| Evidence | Choose datasets or workloads, versions, splits, filters, controls, ablations, metrics, failure accounting, seeds and repeats. Agree on comparison rules before examining results. Offer relevant [catalog](catalog.md) choices and identify missing adapters. |
| Workspace | Show the five effective [storage paths](storage.md) on the execution machine. Ask about overrides, read-only inputs, private data, retention and cleanup. Check permitted downloads, services and sharing destinations. |
| Optional baselines | Which methods and claims matter? Should the agent check the published protocol, adapt the method to the new task, or both? May these runs proceed in the background? |
| Resources | Confirm the machine or allocation, available runtime, per-run needs, resources reserved for foreground work, concurrency ceiling, time and spending limits, retry policy and stop conditions. Show the measured capacity, estimates and uncertainties. |
| Handoff | Which predictions, scores, figures, drafts and rerun instructions are wanted? Agree when to report progress, what merits interruption and which decisions the agent may make independently. |

## Get a decision on the plan

Summarize the proposed file changes, experiment protocol, destinations, resource limits, costs, outputs and unresolved items. Identify which results each comparison can support. Ask the researcher to approve, revise or defer the plan. Include a separate decision on background execution. An explicit instruction approving a specified scope counts. Silence, installing effode and accepting directory defaults do not authorize a run.

Wait for approval before building the scaffold, acquiring research assets or launching jobs. Read-only inspection and planning can continue. If estimates require a pilot, propose its own bounds. Allow approval of the scaffold while runs remain undecided. Implement the agreed work without asking again about routine details. If scope, protocol, permissions or costs change, pause the affected work and show the proposed change for approval.

## Resume without repeating the interview

With the researcher's agreement, keep a private decision record in the project. Use an existing private location or `.effode/plan.local.md`. In Git, first ensure it is untracked and locally excluded using the [storage note procedure](storage.md#reuse-the-decision-across-sessions) for this filename. If private storage is unavailable or declined, summarize decisions in the conversation.

Record the approved scope, any delegated choices, pending decisions, limits and when authorization ends. Link to the storage decision and run records. Keep credentials out. Distinguish proposals from approvals and completed actions. On resume, verify that the project, machine and authorization still match. Check existing jobs before starting more. Treat the note as a record of decisions. Effode itself neither grants permissions nor loads the note.

## Separate the coding session from each worker

Use the coding session for discussion, inspection and approved edits to the research project. The researcher's approval defines the work. The client's controls still determine which actions are available. Follow [Codex sandbox and approval policy](https://learn.chatgpt.com/docs/agent-approvals-security) or [Claude Code tool permissions and Bash sandboxing](https://code.claude.com/docs/en/sandboxing) in the active session. A second chat, subagent or Git worktree alone provides no per-run isolation.

| Where | Responsibility |
| --- | --- |
| Authorized setup environment | Acquire approved assets, review build steps, prepare the pinned image and stage model weights and dependencies. Building third-party code already executes instructions. Use a disposable machine for untrusted builds. Keep credentials, private references and unrelated files out of build contexts and images. |
| Trusted launcher on the execution machine | Review the exact local image, inputs and limits. Start one fresh offline container per run. Only the launcher needs to talk to the local Docker daemon. |
| Baseline container | Process only method-visible inputs. Use private scratch and emit predictions and diagnostics. If the method needs live services, mark it incompatible with this offline path and discuss alternatives. |
| Independent evaluator | Treat worker output as data. Check coverage and score against held-out references outside the worker. Return only authorized evidence to the research project. |

Access to the [Docker daemon](https://docs.docker.com/engine/security/) can confer control over the host. Never expose its socket to a worker, grant the coding agent daemon access, disable sandboxing or add permission exceptions to get a run through. If policy blocks a step, identify the blocked operation. Provide the reviewed instructions to an authorized operator on the execution machine, leave the run pending and continue independent work. Check the resulting evidence before reporting execution.

## Keep baseline work independent

Use the [baseline runner](baselines.md) where supported. Inspect `effode baseline resources` on the execution machine. Plan for the highest concurrency that fits the approved allocation **after** protecting the researcher's work and accounting for other jobs. Schedule timing-sensitive comparisons without interference. Disclose shared hardware and limits on isolation.

Prepare the private review directory with `effode baseline plan FILE`. Show the exact jobs, inputs, images, commands, output destination, concurrency and limits. Ask the researcher to approve this plan in the conversation. Supply `--approved` to `effode baseline start DIRECTORY` only for that approved plan. The flag records the caller's assertion. Recheck capacity before launch. If resources are insufficient, defer work or propose a smaller plan.

Keep each run's inputs, environment, outputs and logs identifiable. Never let a worker edit the researcher's working tree. Report where to check progress and how to stop the work. Continue independent implementation while approved jobs run. If the client cannot keep work running or monitor it after disconnection, explain that limit. Report actual status and retain failures.

Use the [reproduction protocol](reproduction.md) to inspect release completeness, tested behavior and deviations. Compare each published claim to fresh measurements under the original protocol using the agreed rule. Label repairs and reconstructions. Evaluate adaptations on the researcher's task alongside their method under the same evaluation rules. Report published, original and adapted results separately, including missing evidence and uncertainty. Leave the interpretation and publication decision to the researcher.

## Design goals across the research workflow

See [available components](index.md) for current support and [local experiments](experiments.md) for the method interface.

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
