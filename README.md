# effode

**Focus on your research idea and the code that makes it work.**

[![CI](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml/badge.svg)](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml) · [MIT license](LICENSE) · [Contribute](CONTRIBUTING.md) · [Discussions](https://github.com/ericyerongjun/effode/discussions)

Effode (Efficient Code) is building reusable infrastructure for computer science research and engineering. You decide what to investigate, implement your method, and interpret the evidence. Effode’s goal is to handle the recurring work around that contribution, from preparing data and running experiments to generating figures, tables, and engineering reports.

Use individual components in your existing project. You can start with measurements from any language or framework. No paper, baseline, account, or project initialization is required.

## Available today

| I want to | Use | Result |
| --- | --- | --- |
| Turn measured results into a paper table | [`effode report` or `export_report`](docs/reporting.md) | LaTeX table and a record of the values used |
| Generate a figure for a paper or engineering report | [Reporting with the figures extra](docs/reporting.md) | PDF, SVG, or PNG point plot with optional intervals |
| Compare paired task outcomes | [`compare_success`](docs/evaluation.md) | Matched counts, success rates, and a difference with coverage checks |
| Choose where experiments store data and results | [`effode paths` or `Storage.from_config`](docs/storage.md) | Five resolved directories and the source of each setting |
| Inspect a reusable baseline | [`effode recipe validate` or `inspect_recipe`](docs/baseline-recipe.md) | Declaration validation and optional local file verification on supported POSIX systems |

**Early development.** Dataset adapters, managed execution, model integrations, the research catalog, and automated paper reproduction are [planned](docs/roadmap.md). The current reporting tools work with measurements you already have.

## Install

Use Python 3.11 or newer in a virtual environment. Install from GitHub while the project is in development.

```sh
python -m pip install "git+https://github.com/ericyerongjun/effode.git"
effode --help
```

For figure export, install the optional plotting dependencies.

```sh
python -m pip install "effode[figures] @ git+https://github.com/ericyerongjun/effode.git"
```

For a fixed revision, append `@COMMIT_SHA` to the Git URL using the full commit identifier. The installed components work offline. Table export needs no plotting package or TeX installation.

## Where the project is going

The [research workflow](docs/workflow.md) starts with your proposed method. Each stage should accept work you have already done and let you take the results back to your own tools. Reproducing a published method is one way to obtain a comparison when your question calls for it.

Agent research is our first application. The shared tools should also serve systems, retrieval, optimization, and other fields.

## Help build effode

We welcome researchers who can identify repetitive work in their experiments, engineers who can make that work reliable, and contributors who can improve scientific visualization, documentation, datasets, and evaluation.

Read [Contributing](CONTRIBUTING.md), [open an issue](https://github.com/ericyerongjun/effode/issues/new/choose), or [join the discussion](https://github.com/ericyerongjun/effode/discussions). Report vulnerabilities [privately](SECURITY.md).
