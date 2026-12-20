# Run approved baselines in the background

Use the [research interview](workflow.md) to agree on the question, experiments and resource ceiling. The coding agent prepares the batch and explains the choices in the researcher's existing conversation. Ordinary editing, data exploration and reporting work without Docker.

This runner supports independent, offline JSONL prediction trials on **one Linux or macOS machine** with a local Linux Docker engine. Run commands on the execution machine. Use an authorized launcher with access to its Unix socket. Keep the agent client's permissions in effect. Never give a worker the socket.

## Prepare once, isolate every trial

1. In a separately authorized setup step, review the upstream release and build or obtain a Linux image containing the exact method, dependencies and necessary public assets. Record the build instructions, platform, revisions, patches and seeds. Reuse the installed image across runs. Keep secrets, answer keys and unrelated files out of every layer. Use a disposable build machine for unfamiliar code.
2. Prepare the [task selection](experiments.md). Keep it unchanged. The executable reads only the bytes of `inputs.jsonl` on stdin and writes one JSON object with `id` and `prediction` per task on stdout. Send diagnostics to stderr. Verify that every input field is safe to disclose. Host paths in records are unavailable inside the worker.
3. Confirm the program works without internet, host mounts or interactive services and can use writable `/tmp` as UID/GID 65534. The explicit command replaces the image entrypoint and arguments. Images declaring volumes are unsupported. If these conditions change the scientific protocol, record the incompatibility and leave that run pending.

Each trial gets a fresh container from the resolved image ID. Workers have a read-only root, private bounded temporary memory, no external network, no host mounts, dropped capabilities, disabled privilege escalation and limits on CPU, memory, processes, output and elapsed execution time. Scratch disappears on removal. The trusted launcher validates predictions and scores them outside the container. A failed launch never falls back to executing the method on the host.

Containers share the engine kernel and physical hardware. Use a dedicated VM or separate machine for adversarial code or stronger isolation. Schedule latency and resource comparisons on uncontended hardware. Review the [Docker security model](https://docs.docker.com/engine/security/) and [resource constraints](https://docs.docker.com/engine/containers/resource_constraints/).

## Plan and authorize

All `effode baseline` commands return JSON. Keep batch files and run directories private and outside Git.

| Command | Agent action |
| --- | --- |
| `resources` | Inspect the execution host and results volume without starting Docker or writing files. |
| `schema` | Read the installed JSON Schema offline. Construct the batch from the researcher's decisions. |
| `plan FILE` | Check local images, tasks and capacity. Save a new private review directory under the configured results root, or under a named project's runs directory with `--project`. Nothing runs or downloads. |
| `status DIRECTORY` | Before launch, show the review. After launch, inspect each trial and its evidence. |
| `start DIRECTORY --approved` | After explicit authorization, recheck the plan, save the launch record and detach a local supervisor. Keep the returned directory for later sessions. |
| `cancel DIRECTORY` | Request that queued trials stop and active workers be removed. Poll status until settled. Preserve completed evidence. |

Show the researcher the **resolved plan** including the machine, inputs, commands, image IDs, original versus adapted protocols, resource allocations and costs. Verify it still matches their decision immediately before launch. The flag records the caller's assertion of consent. It cannot authenticate a person. If anything material changes, generate and review a fresh plan. Each directory can launch once.

### Batch fields

| Field | Meaning |
| --- | --- |
| `job` | Positive `cpus` (fractional allowed), `memory_mib` and `disk_mib` for each trial. Optional integer `gpus` counts whole devices. Disk bounds combined predictions and diagnostics. |
| `reserve` | Same fields, with zero allowed. Leave enough for foreground research, the OS, host scoring, Docker overhead and other workloads. |
| `max_parallel`, `timeout_seconds` | Positive integer concurrency ceiling and per-container execution timeout. Setup, cleanup and host scoring take additional time. |
| `gpu_ids` | Required for GPU work. Supply only full NVIDIA UUIDs allocated to the researcher. |
| `trials` | Ordered list. Use a separate entry and a unique `label` for each method, seed, protocol or repeat. |

Every trial includes `label`, `protocol` (`original` or `adapted`), `source` (implementation revision, changes and settings), `tasks` (prepared directory relative to the batch file or absolute), `image` (installed reference), `command` (argument array) and `metric`. Never place credentials in the command or records.

Use `exact_match`, `dabench` or `databench` under the [same scoring rules](experiments.md) as the research method, including any required extra. For an independent evaluator, choose `external` and score the validated predictions separately. Completion then means predictions are ready and grading is pending.

An original trial with built-in scoring can declare a `target` containing `citation` (paper version and location), `value` and nonnegative absolute `tolerance` in the same units. Effode reports the signed measured-minus-published difference and inclusive numerical agreement. Follow the [claim review protocol](reproduction.md) before interpreting agreement or disagreement. Compare adaptations against the proposed method on the same new task. Keep failures in the trial ledger.

## How concurrency is chosen

The planner fits the largest number of equal-sized slots within every measured limit, the trial count and the approved ceiling. It reports the limiting resources. Disk must cover retained output budgets for **all** trials plus the reserve. A free slot can start the next trial without waiting for slower peers. Launch can shrink the plan. Dispatch rechecks local headroom and device availability. If no approved slot remains usable after active work finishes, the batch stops as blocked.

- Linux uses CPU affinity, visible cgroup limits and available memory. macOS estimates free plus inactive memory and supports CPU workers. Planning also caps capacity by Docker's reported CPU and total memory. Account for other consumers of a Docker VM separately.
- GPU trials need NVIDIA container support. Only idle whole GPUs with no reported processes are eligible. Numeric visibility masks, MIG and partial GPU sharing are unsupported. Verify model fit and allocation independently. Slot assignments within a batch are disjoint.
- Capacity is a snapshot. CPU quotas limit consumption and do not dedicate cores. Disk checks, GPU probes and foreground reserves cannot prevent interference by unrelated processes. Leave room for metadata and host-side validation, especially unordered predictions. Use an approved pilot to estimate needs.
- One supervisor holds a lock per configured cache. Combine independent trials into one batch and share that cache to coordinate local launches. Separate caches, users and machines require external coordination. A local Docker daemon can operate outside a cluster allocation. Use this runner only when that execution is permitted and bounded on the selected host.

## Resume and clean up

Continue the researcher's main work while trials run. Check status at agreed checkpoints and before reporting. A detached process depends on the host staying up and the session manager allowing background processes. Effode provides no remote service, automatic restart or notification daemon.

Keep `plan.json`, `approved.json` and the numbered trial directories. Plans record task metadata and file identity, size and modification time. Keep versioned, stable inputs for reruns. Each trial records its container name, assigned devices, times and outcome. Only validated predictions receive the final filename. Scoring can fail independently. Treat logs and outputs as untrusted data.

On `interrupted` or `cleanup_required`, inspect `supervisor.log`, trial status and the matching container on the recorded engine. Confirm ownership before removing a leftover. Reconcile active work before launching more. Preserve partial evidence, document missing trials and use a new reviewed directory for retries. Remove only disposable resources you created. Never prune shared images, caches or datasets.
