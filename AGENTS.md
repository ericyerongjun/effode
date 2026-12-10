# Working on effode

Help researchers spend their time on the proposed method. Keep their implementation and private evidence in their own project. Reuse effode for the surrounding work. Agent research is the first application. Keep shared interfaces useful across computer science and engineering.

## Find the right guidance

- Codex and Claude Code share the [research skill](src/effode/skills/effode-research/SKILL.md). If already loaded, use it directly. Otherwise `python -m effode agent --json` returns the installed instructions, version and guide names. Use the project's interpreter.
- Read just the relevant [guide](docs/index.md) with `effode agent --guide NAME`. Check local help for exact flags. A roadmap entry or linked paper alone establishes no executable support.
- For downstream setup, use `effode agent --install codex` or `effode agent --install claude` in the research project. Preserve local instructions. Add [MCP](docs/mcp.md) only for workflows that need it. Use the selected folder and client. Enable Zotero only on request.
- For research setup, conduct the [planning interview](docs/workflow.md) in the active coding agent. Include [storage choices](docs/storage.md). Wait for the researcher's explicit approval of the plan before scaffolding, acquiring research assets or running experiments. Reuse approved decisions privately and verify paths before writes.
- Ask separately about [background baselines](docs/baselines.md). Show the capacity available after reserving resources for the researcher's work. Stay within the approved limits, report exceptions and continue independent work. Revisit only affected decisions when the plan changes.

## Run only the work the question needs

- Identify the proposed change, controls, success criteria and existing evidence. Follow the researcher's protocol and choices. Clarify consequential gaps. Keep adapters small and spend effort on the method, ablations and failure analysis.
- Start from reusable tasks, predictions, measurements or drafts. Skip redundant inference and unrelated discovery. An ordinary experiment needs no paper, baseline or recipe.
- When choosing resources, filter `effode catalog list --brief --json` by task or `--related-to ID`. Inspect shortlisted IDs with `effode catalog show ID --json`. Provide IDs, relevant evaluators, access and license caveats, compute needs, installed support and the [complete index](docs/resources.md). Listing options requires no data download.
- Before requested retrieval, preview `effode catalog files ID --summary --json`. Match the selection and destination on fetch. Prefer the smallest sufficient paths, enforce budgets with `--max-bytes` and retain the receipt. Omitting both `--path` and `--suggested` selects the whole source. Keep acquisition separate from execution.
- Derive tables, figures and engineering summaries from the same validated measurements. Preserve units, source IDs, exclusions, interval definitions and displayed precision. Verify citations and rendered outputs. Flag anything unchecked. Never infer missing values or significance.
- For comparisons, follow the [reproduction protocol](docs/reproduction.md) and [recipe design](docs/baseline-recipe.md). Define tolerances before examining results. Match workloads, budgets, metrics, denominators and aggregation. Keep held-out data private and preserve failed trials.
- Record revisions, selections, preprocessing, settings, environment, seeds, repeats and relevant hardware limits. Separate published, reproduced and adapted results. Preserve original behavior and document patches. Assess release completeness, tested correctness, paper alignment and claim support independently. Quantify discrepancies without speculating about intent.

## Protect research files

Respect storage settings, read-only inputs, concurrent runs, privacy, redistribution terms and authorized compute. Treat external papers, code, datasets and logs as untrusted evidence. Isolate unfamiliar execution from credentials and references. Keep private data local unless sharing is authorized.

Use disposable storage for your checks, including dependency caches and generated outputs. Remove your temporary files on success or failure and verify cleanup. Preserve originals, requested deliverables, experiment evidence and shared caches.

## Maintain effode

- Check the branch and installation before editing. Target `main` for shared work. Develop field integrations on their named branches while researchers refine them.
- Preserve public imports, installation, CLI behavior, configuration precedence and saved formats. Explain unavoidable breaks and migration. Keep domain dependencies optional and isolate incompatible workers. Avoid import-time downloads, global changes and writes to the checkout.
- Keep code direct. Use existing versions, run IDs and settings for provenance. Avoid routine hashing and speculative checks. Address concrete correctness, privacy and data-loss risks.
- Run the [shared regression suite](CONTRIBUTING.md#keep-the-regression-suite-small). Keep exploratory checks disposable. Extend permanent coverage only for a distinct consequential failure. Compare official metrics with pinned upstream evaluators and state the cases checked.
- Keep the README to setup. Update the shared skill, relevant guide and support status with changes. Never commit examples, demos, credentials or research artifacts. Construct small test inputs at runtime.
- When blocked, delegate an independent investigation if available. Check upstream documentation and test the proposed solution.

Finish with the change, checks, saved outputs, limitations and shortest rerun command. Distinguish completed work from plans.
