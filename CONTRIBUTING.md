# Contributing to effode

We welcome researchers, research software engineers, and maintainers. Use [Discussions](https://github.com/ericyerongjun/effode/discussions) to propose a research workflow, volunteer to maintain an integration, or ask about design decisions. Use [issues](https://github.com/ericyerongjun/effode/issues) for reproducible bugs and scoped work.

## Where collaborators can help

- **Research workflows.** Identify recurring work around a new method. Help make it possible to connect an existing implementation without rewriting the experiment.
- **Figures and reports.** Improve scientific plots, LaTeX tables, engineering summaries, accessible labeling, and traceability to measurements.
- **Datasets and benchmarks.** Document access terms, stable identifiers, split semantics, and evaluator versions. Verify scores against upstream.
- **Infrastructure.** Test installation, storage on shared Linux servers, failure recovery, and portability.
- **Independent verification.** Repeat a result, publish permitted evidence, and document disagreements or missing information.
- **Documentation and community.** Clarify installation, review contributions, triage issues, and help new contributors.

## Keep the regression suite small

Use the [shared suite](tests/test_regressions.py) first. A pull request can be complete without adding a test. Tell reviewers what you checked and what you observed. Manual checks and upstream comparisons are useful evidence, especially for figures and scientific protocols.

Keep a permanent case only when you can name a realistic failure that would otherwise escape the suite and matter to users. Prefer a short regression that fails before the fix and passes afterward. Extend or replace an existing case when it exercises the same behavior. Avoid routine success cases for every helper, large combinations of equivalent inputs, and assertions about implementation details. We have no test-count or line-coverage target.

## Add a catalog choice

Maintain the shared inventory on `main`. Add an `Entry` to [datasets](src/effode/_datasets.py) or [baseline code](src/effode/_baselines.py). Choose a unique, stable ID. Describe the research task, upstream source, access and reuse limits, and what remains external. Use existing topic tags where possible. Name an adapter only when it exists and identify its branch.

For direct retrieval, verify the public repository, full commit ID, and suggested paths against upstream. Inspect `effode catalog files ID --suggested` and exercise a small transfer in disposable storage when feasible. Leave gated, external, or unverified distribution routes manual. Regenerate the browsable list with `effode catalog list --markdown > docs/resources.md`. Commit only the metadata and documentation. State what you checked in the pull request.

## Development checks

Keep the README focused on initial setup. Put instructions shared by Codex and Claude Code in the [research skill](src/effode/skills/effode-research/SKILL.md). Keep task details in one [guide](docs/index.md) under `docs/`. The wheel packages these files for offline use through `effode agent --guide NAME`. Update the relevant guide when changing an interface or support status.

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

Run `python -m pytest` for the shared offline suite. The development group includes plotting dependencies. CI runs the suite against installed wheels on Linux, macOS, and Windows, including one Linux build with plotting, MCP and a real offline Docker worker. To run the isolation regression locally, set `EFFODE_TEST_IMAGE` to the installed Alpine reference pinned in CI. The test starts disposable containers on the selected local engine.

## Working agreement

Target `main` for shared pipeline changes. Each research field has a long-lived branch, starting with [`data-agent`](https://github.com/ericyerongjun/effode/tree/data-agent). Base field contributions on that branch and select it as the pull request target. Keep topic code under its Python module. Bring shared fixes from `main` into topic branches regularly. Propose generally useful components for `main` once their interfaces have worked across projects. Register new field branches in the README and CI push list.

Discuss changes to public interfaces, file formats, or scientific protocols before a large implementation. For a focused fix, open a pull request directly. Work on a separate branch and keep the change reviewable.

Document the behavior and limitations. Keep one-off verification scripts local. Generate any necessary test inputs in temporary directories. Keep demonstrations, example projects, datasets, papers, credentials, and experiment outputs out of the repository. Link to upstream materials and state their access conditions.

Use disposable directories for verification downloads, environments, caches, and outputs. Remove them after recording what was checked, including after a failed run. Preserve user-owned files and intentional deliverables. CI rejects common data and output formats and individual files above 5 MiB. Review the staged files for smaller or differently named artifacts too.

Separate paper claims, fresh measurements, and adapted results. Report exclusions, failures, and deviations. Preserve historical findings when corrections arrive. Describe the observed behavior without attributing intent.

## Review and stewardship

Maintainers review correctness, compatibility, evidence, and maintenance cost. The repository owner coordinates releases and grants additional maintainer access. Propose ongoing ownership in Discussions with the area you can support. Maintainers should recuse themselves from adjudicating disputed claims about their own work.

Contributions are distributed under the [MIT license](LICENSE). Only contribute material you have the right to share. Third-party code, datasets, models, and papers retain their own terms.

Follow the [conduct policy](CODE_OF_CONDUCT.md). Report vulnerabilities [privately](SECURITY.md).
