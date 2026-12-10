# Agent research catalog

**[Browse all packaged datasets and baseline implementations](resources.md)**. The index is curated and grows with contributions. It includes resources that require manual access. The research notes below give additional context and reading.

## Discover locally

`effode catalog list` and `effode catalog show ID` read the installed inventory offline. Every catalog command accepts `--json`. Use `effode agent` to read the same workflow that coding agents can install in a research project.

For agent discovery, start with `effode catalog list --brief --json` and narrow the search with any of the filters below. The response contains the matching `count` and an ordered `entries` list. Each entry includes `id`, `name`, `kind`, `downloadable` and `adapter_installed`. Use `effode catalog show ID --json` for the shortlisted resources before recommending a protocol or downloading files.

| Command | Purpose |
| --- | --- |
| `effode catalog list [--kind dataset\|baseline] [--topic TAG] [--search TEXT] [--downloadable]` | Filter by exact topic, all search words, kind, or direct retrieval. The JSON response includes each entry's details. |
| `effode catalog list --related-to ID` | Find baseline code associated with a workload, or workloads associated with a baseline. Check protocol compatibility separately. An empty list means no link is recorded. |
| `effode catalog show ID` | Inspect source, revision, suggested paths, paper, restrictions, adapter, and required branch where known. |
| `effode catalog files ID` | Query upstream metadata. Preview files, byte counts, unsupported objects, and destination without saving payloads. Add `--summary` to omit individual paths. |
| `effode catalog fetch ID` | Save the selection in a new directory and record its provenance. |

For **files** and **fetch**, repeat `--path FILE_OR_DIRECTORY` to select exact paths and directory contents, or pass `--suggested` to use the curated selection. Neither flag means **the entire pinned source**, which may be large. Always preview the same selection and destination you intend to fetch. Suggestions can be useful for inspection while omitting dependencies, licenses, other splits, weights, or files needed for execution.

Use `--config PROFILE` for [storage](storage.md) or `--output DIRECTORY` to override the destination. Datasets default to `ID/REVISION` below the configured dataset root. Baselines default to `baselines/ID/REVISION` below the cache root. Choose another new directory for a different selection of the same revision. Keep changes to baseline code in durable project storage.

On **fetch**, `--max-bytes N` rejects a selection above the budget before file contents transfer. Sizes cover selected files, excluding metadata, network overhead, and filesystem allocation. The final `.effode-source.json` records the upstream source, revision, and exact paths. An absent or unreadable receipt indicates an incomplete selection. Keep the receipt private if it contains local paths.

## Access and execution

Direct retrieval uses anonymous public Hugging Face dataset or GitHub file endpoints. Provider quotas apply. For gated or manually distributed resources, follow the upstream terms and use the local files with a compatible adapter. A snapshot contains regular files at one revision, without Git history. GitHub submodules, symlinks, unresolved LFS pointers, and truncated trees need upstream tools. A repository can also reference separately distributed assets.

Upstream terms can differ between code and data. In particular, the [DABench Hub card](https://huggingface.co/datasets/infiagent/DABench) lists Apache-2.0 while the [authors' release notes](https://github.com/InfiAgent/InfiAgent/blob/3d6c4a70198e0a41fadf539f5b43c88b8c1a2d9c/examples/DA-Agent/README.md) label the data CC BY-NC 4.0. Resolve the terms for your intended use before relying on that release.

An installed adapter means the named effode integration is present. Check its optional dependencies and supported scope. A downloaded baseline still needs review, an isolated environment, configuration, and evaluation under the intended protocol. Follow the [reproduction protocol](reproduction.md) before reporting a reproduced result.

## Python and agent access

Import `catalog` from `effode`. Use `list_entries`, `get`, or `describe` offline. `plan` returns the destination, files, and total bytes. `fetch` returns the saved directory. For a disposable experiment, use `catalog.temporary` as a context manager. It removes its own selection under the configured temporary root on exit. Pass `paths` or `suggested=True` and the same byte limit to control retrieval.

For project-local discovery, use `effode agent --install codex --project DIRECTORY` or `effode agent --install claude --project DIRECTORY`. These install the portable skill under `.agents/skills` or `.claude/skills`. Restart the agent session if needed. Installation leaves existing differing files untouched. Other agents can read `effode agent --json` on demand. Package installation alone does not change agent settings.

## Research context

Choose a resource by what your experiment needs to observe. Recorded conversations can answer questions about the next action. To measure whether the action solved a task, many benchmarks also need the resulting environment state.

Browse the upstream data, scoring code, and methods below without cloning them. **Listing a project does not imply an effode integration.** See [available components](index.md) for executable support. The linked projects retain their own terms.

## Work with recorded data

| Research question | Source | Selection and access |
| --- | --- | --- |
| Which tool should the model call, or should it ask for clarification? | [ToolACE](https://huggingface.co/datasets/Team-ACE/ToolACE) | Synthetic conversations in a public training split. Keep later turns and reference responses out of first-turn inputs. Describe any held-out subset you create. See [ToolACE extraction](toolace.md). |
| Where do coding agents fail? | [SWE-Gym OpenHands trajectories](https://huggingface.co/datasets/SWE-Gym/OpenHands-Sampled-Trajectories) | Inspect recorded actions, patches, and outcomes. Group attempts by issue before splitting data so the same issue cannot appear on both sides. |
| Does action prediction generalize to unseen websites? | [Mind2Web data](https://huggingface.co/datasets/osunlp/Mind2Web) and [evaluation](https://github.com/OSU-NLP-Group/Mind2Web) | Report cross-task, cross-website, and cross-domain results separately. Obtain test archives from the authors and keep extracted files private. Offline step accuracy alone cannot establish live task completion. |

## Choose a benchmark and evaluator

| Target | Upstream protocol | What to budget for and report |
| --- | --- | --- |
| Function calls | [BFCL V4](https://gorilla.cs.berkeley.edu/leaderboard.html) and [evaluator](https://github.com/ShishirPatil/gorilla/tree/main/berkeley-function-call-leaderboard) | Use the [effode file exchange](bfcl.md) for the full `simple_python` category. Match the parser and evaluator version. A category score covers only that category. |
| Multi-turn customer service | [τ²-Bench](https://arxiv.org/abs/2506.07982) and [simulator](https://github.com/sierra-research/tau2-bench) | Budget for the simulated user and repeated trials. Pin domain, tasks, models, and grading rules. [Pass^k](https://arxiv.org/abs/2406.12045) measures success on all k trials. |
| General assistant questions | [GAIA](https://huggingface.co/datasets/gaia-benchmark/GAIA) and [leaderboard](https://huggingface.co/spaces/gaia-benchmark/leaderboard) | Access is gated. Preserve attachments. Validation answers are available for local development. Test answers are private. Respect the restrictions on public redistribution. |
| Repository bug fixes | [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified) and [evaluation harness](https://www.swebench.com/SWE-bench/guides/evaluation/) | Budget disk space for container images. Apply saved patches and run the prescribed tests. Report resolution on the named split and disclose infrastructure failures. |
| Terminal tasks | [Terminal-Bench 2.0](https://github.com/harbor-framework/terminal-bench-2) | Run task verifiers in isolated environments through Harbor. Record time limits, attempts, and verifier failures. |
| Interactive websites | [WebArena](https://github.com/web-arena-x/webarena) | Provision the sites, reset state between trials, and run task evaluators while the relevant state is available. |
| Desktop applications | [OSWorld](https://github.com/xlang-ai/OSWorld) | Provision a supported virtual environment. Match the machine image, observations, and action budget. Preserve the evaluator result before reset. |

For a comparison, keep the same task IDs, evaluator revision, and budget across methods. Record every attempted trial, including failures. Label subsets and protocol changes in the result.

## Find a baseline or related method

- [ReAct](https://github.com/ysymyth/ReAct) provides task-specific prompts and implementations for studying interleaved reasoning and action.
- [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) provides a compact coding agent for comparisons on repository tasks.
- [AgentLab](https://github.com/ServiceNow/AgentLab) provides browser agents and experiment tooling for comparing web policies.

These are candidates for comparison. Follow the [reproduction protocol](reproduction.md) to distinguish published scores, fresh runs, and adaptations.

## Broaden the search

Use [Yehudai et al.](https://aclanthology.org/2026.findings-acl.1330/) to survey agent capabilities and [Mohammadi et al.](https://arxiv.org/abs/2507.21504) to compare evaluation designs. Community indexes cover [training datasets](https://github.com/voidful/awesome-agent-dataset), [trajectory analysis](https://github.com/YintongHuo/awesome-agent-trajectory), and [benchmarks](https://github.com/RDI-Foundation/awesome-agent-benchmarks).

To [contribute](../CONTRIBUTING.md) a resource, identify the research question, link the original release and scorer where available, and flag the access or evaluation constraint most likely to affect a study.
