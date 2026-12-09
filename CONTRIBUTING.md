# Contributing to effode

We welcome researchers, research software engineers, and maintainers. Use [Discussions](https://github.com/ericyerongjun/effode/discussions) to propose a research workflow, volunteer to maintain an integration, or ask about design decisions. Use [issues](https://github.com/ericyerongjun/effode/issues) for reproducible bugs and scoped work.

## Where collaborators can help

- **Research workflows.** Identify recurring work around a new method. Help make it possible to connect an existing implementation without rewriting the experiment.
- **Figures and reports.** Improve scientific plots, LaTeX tables, engineering summaries, accessible labeling, and traceability to measurements.
- **Datasets and benchmarks.** Document access terms, stable identifiers, split semantics, and evaluator versions. Verify scores against upstream.
- **Infrastructure.** Test installation, storage on shared Linux servers, failure recovery, and artifact integrity.
- **Independent verification.** Repeat a result, publish permitted evidence, and document disagreements or missing information.
- **Documentation and community.** Clarify installation, review contributions, triage issues, and help new contributors.

## Development checks

Use an isolated Python 3.11+ environment with pip 25.1 or newer. From the repository root, install the editable package and run the same checks as CI.

```sh
python -m pip install --upgrade pip
python -m pip install --group dev -e .
ruff check src tests
ruff format --check src tests
python -m mypy
python -m pytest
python -m build
```

The development group includes plotting dependencies. The tests run offline after installation. The distribution job builds a wheel from the source archive and tests that installed wheel. Keep the packaged schema and its validation tests synchronized. For cross-platform changes, inspect the operating system matrix before claiming support.

## Working agreement

Discuss changes to public interfaces, file formats, or scientific protocols before a large implementation. For a focused fix, open a pull request directly. Work on a separate branch and keep the change reviewable.

Document the behavior, tests run, and limitations. Include regression coverage for fixes. Generate small test inputs in temporary directories. Keep demonstrations, example projects, datasets, papers, credentials, and experiment outputs out of the repository. Link to upstream materials and state their access conditions.

Separate paper claims, fresh measurements, and adapted results. Report exclusions, failures, and deviations. Preserve historical findings when corrections arrive. Describe the observed behavior without attributing intent.

## Review and stewardship

Maintainers review correctness, compatibility, test evidence, and provenance. The repository owner coordinates releases and grants additional maintainer access. Propose ongoing ownership in Discussions with the area you can support. Maintainers should recuse themselves from adjudicating disputed claims about their own work.

Contributions are distributed under the [MIT license](LICENSE). Only contribute material you have the right to share. Third-party code, datasets, models, and papers retain their own terms.

Follow the [conduct policy](CODE_OF_CONDUCT.md). Report vulnerabilities [privately](SECURITY.md).
