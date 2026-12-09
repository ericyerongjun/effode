# Agent research catalog

Choose a resource by what your experiment needs to observe. Recorded conversations can answer questions about the next action. To measure whether the action solved a task, many benchmarks also need the resulting environment state.

Browse the upstream data, scoring code, and methods below without cloning them. **Listing a project does not imply an effode integration.** See [available components](../README.md#available-today) for executable support. The linked projects retain their own terms.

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
