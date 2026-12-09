# effode

**Focus on your research idea and the code that makes it work.**

[![CI](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml?query=branch%3Amain) · [MIT license](LICENSE) · [Contribute](CONTRIBUTING.md) · [Discussions](https://github.com/ericyerongjun/effode/discussions)

Effode (Efficient Code) provides reusable components for computer science research and engineering. Bring your method as a Python callable, an executable, or saved predictions. Effode can prepare a fixed workload, run the method, score the outputs, and turn measurements into tables and figures.

Use individual components in your existing project. You can start with measurements from any language or framework. No paper, baseline, account, or project initialization is required.

## Choose datasets and baseline code

Browse the [complete packaged list](docs/resources.md) on GitHub or search it locally with `effode catalog list`. Use `effode catalog list --related-to ID` to find baseline code for a dataset. The [catalog guide](docs/catalog.md) explains how to filter by topic, preview file sizes, and download just the selected paths. Baseline retrieval saves source code without running it.

**Working through a coding agent?** Give it the [effode research instructions](src/effode/skills/effode-research/SKILL.md) or ask it to read `effode agent --json` in your environment. It can present relevant choices with IDs, terms, storage requirements, and available adapters before fetching anything.

For automatic discovery in later sessions, run `effode agent --install codex` or `effode agent --install claude` from your research project after installing effode. This adds a project-local skill and preserves existing instructions. No global configuration is changed.

## Research branches

The standard installation includes the shared pipeline and [data-agent integrations](docs/data-agent.md). Use `effode catalog list --topic data-agent` to find relevant datasets and baseline code. Each field has a development branch where collaborators can refine integrations before merging them into `main`. Target [`data-agent`](https://github.com/ericyerongjun/effode/tree/data-agent) for new work in this field.

## Available today

| I want to | Use | Result |
| --- | --- | --- |
| Find agent datasets, benchmarks, and related methods | [Research catalog](docs/catalog.md) | Upstream links, access requirements, and grading considerations |
| Load data from local files, ZIP archives, or Hugging Face | [Data readers](docs/data.md) | Records for your own selection and preprocessing |
| Run a data agent on tables | [Data-agent guide](docs/data-agent.md) | Prepare InfiAgent-DABench or SemEval DataBench tasks, provide per-task workspaces, and score answers |
| Extract an agent task | [ToolACE first turns](docs/toolace.md) | Filtered tasks with later responses held out |
| Evaluate function calls with BFCL V4 | [BFCL file exchange](docs/bfcl.md) | Prepare the full `simple_python` category, export predictions, and import per-task outcomes from the separate upstream grader |
| Run my method or a baseline on the same tasks | [`run`, `prepare`, and `predict`](docs/experiments.md) | Reusable task selection and per-task predictions |
| Score existing predictions | [`evaluate`](docs/experiments.md#score-and-report) | Mean custom score or text agreement, with optional per-task scores |
| Turn measured results into a paper table | [`effode report` or `export_report`](docs/reporting.md) | LaTeX table and a record of the values used |
| Generate a figure for a paper or engineering report | [Reporting with the figures extra](docs/reporting.md) | PDF, SVG, or PNG point plot with optional intervals |
| Compare paired task outcomes | [`compare_success`](docs/evaluation.md) | Matched counts, success rates, and a difference with coverage checks |
| Choose where experiments store data and results | [`effode paths` or `Storage.from_config`](docs/storage.md) | Five resolved directories and the source of each setting |
| Inspect a reusable baseline | [`effode recipe validate` or `inspect_recipe`](docs/baseline-recipe.md) | Method ID, version, and origin from the declaration |

**Early development.** Start with the [experiment interface](docs/experiments.md) to connect several stages. Local execution is for trusted code. Managed workers, provider adapters, and automated paper reproduction are [planned](docs/roadmap.md). Catalog listings link to upstream work and indicate where separate tools are needed.

## Install

Use Python 3.11 or newer in a virtual environment. Install from GitHub while the project is in development.

```sh
python -m pip install "git+https://github.com/ericyerongjun/effode.git"
effode --help
```

The base package handles local data, experiments, scoring, and LaTeX tables offline. For SemEval DataBench scoring, add the `databench` extra. For Hub streaming or plotting, select the `huggingface` or `figures` extra. Install both together with the following command.

```sh
python -m pip install "effode[huggingface,figures] @ git+https://github.com/ericyerongjun/effode.git"
```

For a fixed revision, append `@COMMIT_SHA` to the Git URL using the full commit identifier. On shared servers, [configure storage](docs/storage.md) before preparing large workloads. Table export needs no TeX installation.

## Where the project is going

The [research workflow](docs/workflow.md) starts with your proposed method. Each stage should accept work you have already done and let you take the results back to your own tools. Reproducing a published method is one way to obtain a comparison when your question calls for it.

Agent research is our first application. The shared tools should also serve systems, retrieval, optimization, and other fields.

## Help build effode

We welcome researchers who can identify repetitive work in their experiments, engineers who can make that work reliable, and contributors who can improve scientific visualization, documentation, datasets, and evaluation.

Read [Contributing](CONTRIBUTING.md), [open an issue](https://github.com/ericyerongjun/effode/issues/new/choose), or [join the discussion](https://github.com/ericyerongjun/effode/discussions). Report vulnerabilities [privately](SECURITY.md).
