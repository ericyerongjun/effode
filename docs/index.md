# Choose the next research step

Use `effode agent --guide NAME` offline for the next decision. The linked guide names below are valid arguments. Check command flags with `--help`.

| Starting point | Guide | Action |
| --- | --- | --- |
| Project setup | [workflow](workflow.md) | Agree on the scaffold, protocol, storage and execution permissions in the coding agent. |
| A method or paper question | [brainstorm](brainstorm.md) | Structure the discussion with `effode brainstorm`. Check a small claim with `effode verify`. |
| Research question | [catalog](catalog.md) | Narrow `effode catalog list --brief --json` with `--search` or `--topic`. Check linked baselines, size and access before retrieval. |
| A large workload | [storage](storage.md) | Run `effode paths --json`. Use `EFFODE_HOME` for one volume or choose individual directories. Check third-party caches separately. |
| Local, ZIP or Hub records | [data](data.md) | Read records, filter the selection and preserve source IDs. |
| Agent benchmarks | [data-agent](data-agent.md), [toolace](toolace.md), [bfcl](bfcl.md) | Choose table tasks, recorded first turns or BFCL file exchange. Check supported splits and grading limits. |
| Method or predictions | [experiments](experiments.md) | Fix the task selection. Run a callable or executable, or rescore saved predictions by ID. |
| Paired task outcomes | [evaluation](evaluation.md) | Check population coverage and compare binary successes under the same protocol. |
| Measured results | [reporting](reporting.md) | Use `effode report` for a LaTeX table, optional plots and a manifest. Preserve units and interval definitions. |
| Papers or slides | [mcp](mcp.md) | Connect a chosen folder, read sources and save new drafts. Enable Zotero only on request. |
| Paper discovery or a private vault | [papers](papers.md) | Search arXiv or Hugging Face daily papers, ingest by ID or PDF, and keep notes in private storage. |
| Browser bench for one project | [ui](ui.md) | Bind a named project, then open `effode ui` on localhost. |
| A published claim | [baseline-recipe](baseline-recipe.md), [reproduction](reproduction.md) | Validate the declaration, inspect the release and test the claim separately. |
| Background comparisons | [baselines](baselines.md) | Check capacity, reserve resources for foreground work and plan isolated runs. |

See [roadmap](roadmap.md) for planned capabilities.

## Install

Reuse the project's Python 3.11+ environment. For a new environment, run `python3 -m venv .venv` and `source .venv/bin/activate` on macOS or Linux. In Windows PowerShell use `py -3 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`. Install from Git with the project's package manager or pip.

```sh
python -m pip install "git+https://github.com/ericyerongjun/effode.git"
python -m effode --version
```

If the shell cannot find `effode`, use that environment's interpreter with `-m effode`. Respect existing pins.

## Connect the project skill

From the research project root, run the command for the active client. The skill works without MCP. No global configuration changes are needed.

| Client | Install | Project location | Invoke |
| --- | --- | --- | --- |
| Codex | `python -m effode agent --install codex` | `.agents/skills/effode-research` | `$effode-research` |
| Claude Code | `python -m effode agent --install claude` | `.claude/skills/effode-research` | `/effode-research` |

If you use both clients, run both commands. Open a new session in that project if the client has not discovered the skill. To work immediately, read `python -m effode agent --json` once. It includes the installed version, the shared instructions and available guide names. Verify offline access with `python -m effode agent --guide experiments`. Add `--json` for structured output. Follow relative Markdown links by passing the target filename without its extension as the next guide name.

If an upgrade leaves a differing local skill, the installer stops to preserve edits. Compare the project's skill with `python -m effode agent` and merge the relevant changes. When local notes and the package disagree about an interface, check the installed command's `--help` and guide. If `--guide` is unavailable, check the selected interpreter and project pin before upgrading.

During setup follow the [planning interview](workflow.md), including [storage](storage.md#first-setup-with-codex-or-claude-code). The coding agent asks the questions in the current conversation. Effode commands remain scriptable. Installing the skill alone does not start an interview or a run.

## Optional components

The base package covers catalog retrieval, local experiments, table task adapters and LaTeX export.

| Extra | Needed for |
| --- | --- |
| `huggingface` | Streaming through Hugging Face Datasets |
| `databench` | Upstream SemEval DataBench scoring |
| `figures` | PNG, PDF and SVG plots |
| `mcp` | The local document and reporting server |
| `papers` | Extract PDF text into the private paper vault |

Keep the installed revision. Replace `EXTRAS` with the required names, comma-separated.

- For Git, get the source URL and full commit from the project lock or effode's entry in `python -m pip freeze`. Substitute both in `python -m pip install "effode[EXTRAS] @ git+URL@COMMIT"`.
- For editable installs, run `python -m pip install -e ".[EXTRAS]"` from the same effode checkout.

Resolve an unknown source before changing dependencies. Run `python -m pip check` and verify the requested operation.

## Recover and report

After interruption, inspect receipts, manifests and partial files. Reuse completed work and choose fresh output paths. Check task counts, failures and metrics. Report evidence, limitations, saved paths and the shortest rerun command. Remove disposable checks and preserve requested outputs.
