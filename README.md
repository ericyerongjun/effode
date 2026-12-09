# effode

**Reproduce once. Verify independently. Reuse everywhere.**

[![CI](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml/badge.svg)](https://github.com/ericyerongjun/effode/actions/workflows/ci.yml) · [MIT license](LICENSE) · [Contribute](CONTRIBUTING.md) · [Discussions](https://github.com/ericyerongjun/effode/discussions)

Effode (Efficient Code) provides reusable components for computer science experiments. The goal is to let researchers spend their time developing methods while keeping baseline comparisons independently verifiable.

**Early development.** The current package resolves storage locations, checks baseline declarations and local file digests, and compares paired task outcomes. The research catalog, experiment runner, and PDF reproduction engine are [planned](docs/roadmap.md).

## Install

Use Python 3.11 or newer in a virtual environment. Install directly from GitHub while the project is in development.

```sh
python -m pip install "git+https://github.com/ericyerongjun/effode.git"
effode --version
```

For reproducible experiments, append `@COMMIT_SHA` to the Git URL using the full commit identifier. After installation, the current components work offline without initialization, an account, or a GPU.

## Choose a component

| Goal | Interface | What you get |
| --- | --- | --- |
| Choose storage on a workstation or shared server | [`effode paths` or `effode.Storage.from_config`](docs/storage.md) | Five resolved directories and the source of each setting |
| Check a baseline declaration | [`effode recipe validate FILE` or `effode.recipes.inspect_recipe`](docs/baseline-recipe.md) | Schema validation and a digest without executing research code |
| Verify source and patch files | [`effode recipe validate FILE --verify-files`](docs/baseline-recipe.md) | Local SHA-256 verification on supported POSIX systems |
| Compare two methods on the same tasks | [`effode.evaluation.compare_success`](docs/evaluation.md) | Paired counts and a difference in success rates with strict coverage checks |

Use `effode --help` for command options. Both inspection commands accept `--json`. See the [reproduction protocol](docs/reproduction.md) for how we distinguish a paper’s claim, its implementation, and a measured result.

## Help build effode

We are looking for dataset maintainers, benchmark reviewers, infrastructure engineers, and researchers willing to verify results independently. Agent research is our first application. We also welcome contributors working in systems, retrieval, optimization, and other CS fields.

Read [Contributing](CONTRIBUTING.md), [open an issue](https://github.com/ericyerongjun/effode/issues/new/choose), or [join the discussion](https://github.com/ericyerongjun/effode/discussions). Report vulnerabilities [privately](SECURITY.md).
