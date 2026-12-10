# effode

[![CI](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml?query=branch%3Amain) · [MIT](LICENSE) · [Dataset and baseline index](docs/resources.md) · [Contribute](CONTRIBUTING.md) · [Discussions](https://github.com/ericyerongjun/effode/discussions)

**Bring your research idea, method, or existing results.** Effode helps you choose datasets and baselines, run comparisons, score predictions, and prepare tables, figures, manuscripts, and slides. Keep your code in your own project. Use only the stages you need.

[Install](#install) · [Use a coding agent](#use-a-coding-agent) · [Choose a component](#available-today) · [Connect Zotero, Word and PowerPoint](docs/mcp.md)

## Use a coding agent

If you work entirely through an agent, paste this into your research project’s chat.

> Install effode from https://github.com/ericyerongjun/effode.git in this project’s Python environment. Read `effode agent --json`. Start from my research question and the code or results I already have. Show me relevant datasets, linked baselines, evaluators and download sizes before fetching anything. Keep my method here. If I need paper or slide tools, follow https://github.com/ericyerongjun/effode/blob/main/docs/mcp.md and let me choose the folder to share.

For future sessions, run **one** of `effode agent --install codex` or `effode agent --install claude` in your own project. This saves a project-local skill. Other agents can read `effode agent` directly. The [skill](src/effode/skills/effode-research/SKILL.md) explains the workflow. [MCP](docs/mcp.md) gives a compatible client callable tools.

Already have the skill? The installer preserves differing local files. Ask your agent to compare them with `effode agent` after an upgrade and keep your project-specific instructions.

## Install

Use **Python 3.11+** and **Git**. Start in your own project. If you already have a Python environment, activate it and skip the first two commands.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "git+https://github.com/ericyerongjun/effode.git"
effode --version
effode catalog list --topic data-agent
```

On Windows PowerShell, use `py -3 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` for the first two commands. If the shell cannot find `effode`, use `python -m effode` in the same environment.

The last command lists installed catalog entries offline. It downloads no research data. There is no project initialization step. To repeat an experiment with the same package revision, append `@COMMIT_SHA` to the Git URL.

**Working on a server?** Run `effode paths` before fetching data. Set `EFFODE_HOME` to a volume with enough space, or [configure separate directories](docs/storage.md) for datasets, cache, results, intermediates and temporary files.

### Optional components

Choose the extras you need in the brackets. The base install already includes local experiments, the catalog, both data-agent task adapters and LaTeX table export.

| Extra | Adds |
| --- | --- |
| `mcp` | Local tools for papers, Zotero Desktop, Word and PowerPoint |
| `figures` | PDF, SVG and PNG plots, including figures for documents and slides |
| `huggingface` | Streaming through Hugging Face Datasets |
| `databench` | The upstream SemEval DataBench answer comparator |

For paper and slide work, install both document and plotting support in one step.

```sh
python -m pip install "effode[mcp,figures] @ git+https://github.com/ericyerongjun/effode.git"
```

For **Codex**, run these commands from your research project. Choose a dedicated folder for papers and outputs.

```sh
mkdir -p "$HOME/effode-papers"
effode mcp --workspace "$HOME/effode-papers" --install-codex .
```

Open a new session in the trusted project. Check `/mcp` in the Codex CLI and ask Codex to list the shared files using effode. This registers tools in the project’s `.codex/config.toml`. The research skill is optional. Edits go to new files.

See the [MCP guide](docs/mcp.md) for **Claude**, **Zotero**, tool selection and upgrading an existing registration. Zotero access requires an explicit `--zotero` flag.

## Available today

| Start with | What to use |
| --- | --- |
| A research question | Browse the [dataset and baseline index](docs/resources.md). Use `effode catalog list --related-to ID` to find linked implementations. |
| A dataset or baseline to download | [Preview files and sizes](docs/catalog.md), choose paths and a byte limit, then fetch a pinned selection. Some resources require upstream access. Retrieving code does not run or verify it. |
| Local files, ZIP or Hub records | [Read and filter records](docs/data.md) or [extract ToolACE first turns](docs/toolace.md). |
| A data agent | [Run table tasks](docs/data-agent.md) with InfiAgent-DABench or SemEval DataBench. Both adapters ship on `main`. |
| A method or baseline | [Prepare once, predict and evaluate](docs/experiments.md) using a Python callable, an executable in any language, or saved predictions. [Inspect baseline recipes](docs/baseline-recipe.md). |
| Predictions | [Rescore by task ID](docs/experiments.md#score-and-report), [compare paired outcomes](docs/evaluation.md), or [exchange BFCL V4 files](docs/bfcl.md) with the separate grader. |
| Measured results | [Export a table and figures](docs/reporting.md) from the same measurements. Keep the report manifest with the paper. |
| A paper, draft or talk | [Use MCP](docs/mcp.md) to read PDF pages or indexed Zotero text, prepare Markdown, LaTeX or BibTeX, and create or revise editable Word and PowerPoint files. |

Effode is in early development. Check each benchmark’s supported protocol before comparing scores. Managed execution, model provider adapters and automated paper reproduction are on the [roadmap](docs/roadmap.md).

## Help build effode

We welcome researchers, engineers and maintainers. Tell us which part of your [research workflow](docs/workflow.md) still takes too much time. Start a [discussion](https://github.com/ericyerongjun/effode/discussions), [report a bug](https://github.com/ericyerongjun/effode/issues/new/choose), or [contribute a component](CONTRIBUTING.md). Report vulnerabilities [privately](SECURITY.md).

Use `main` for shared infrastructure. We develop field integrations on topic branches, starting with [data-agent](https://github.com/ericyerongjun/effode/tree/data-agent), and merge them into `main` for general use.
