# How effode should verify a paper claim

**Reproduce once. Verify independently. Reuse everywhere.**

This optional workflow helps researchers investigate prior work or prepare a baseline. The [main research workflow](workflow.md) can proceed independently.

**Proposed protocol.** [Common recipe](baseline-recipe.md)

The [baseline runner](baselines.md) can already execute prepared offline prediction trials, score supported outputs and compare an original measurement with a stated numerical tolerance. The researcher and agent still establish protocol compatibility, audit the implementation and interpret the evidence.

The reproduction engine should be a client of effode’s normal pipeline. Every method uses the same source resolver, dataset manifests, execution workers, trial accounting, storage, and evaluation interfaces. A paper reader prepares inputs to these components. It cannot certify its own reconstruction.

## 1. Preserve the original experiment

Start with an exact paper version and a specific assertion. Identify the comparison, population, measurement, uncertainty, and what evidence could refute the assertion. Freeze the test rule and resource budget before inspecting outcomes. Keep a list of untested claims.

Run the relevant paths below through effode. Reuse raw outputs whenever a scoring change alone answers the question.

| Path | What stays fixed | What it establishes |
| --- | --- | --- |
| As released | Pinned original source, documented command, defaults, and upstream evaluator | What an independent user obtains from this release. Preserve errors and original logs. |
| Independent scoring | The same raw outputs, task IDs, and trial ledger | Whether the stated metric and denominator yield the reported score. Use the pinned official evaluator where applicable and cross-check small cases independently. |
| As described | Paper-defined settings and protocol, with explicit uncertainty about omitted details | Whether the described procedure supports the claim. Record any implementation or configuration changes. |
| Controlled variants | Matched inputs, seeds, budgets, and environment wherever applicable | Which observed differences affect the conclusion. Vary one factor at a time or test justified interactions. |
| Adapted baseline | The researcher’s new task and evaluation protocol for every method | How the method transfers to a different experiment. This receives a separate result. |

Effode orchestrates the untouched upstream run through an adapter. Preserve upstream preprocessing and runtime behavior even when effode defaults differ. Validate that the adapter is transparent on a small direct reference run. If the original execution fails, retain the failure and give any repair a distinct revision. If the official scorer requires live state, capture the necessary evidence before teardown. State when independent rescoring is impossible.

Without author code, search supplements, archives, and cited methods. If none suffice, reconstruct the method from the description, record each inference, and test alternative plausible interpretations where material. Mark author-release checks unavailable. Never describe reconstructed behavior as something the authors did.

## 2. Answer four separate questions for every claim

### Is the release complete enough?

Test in a clean environment with empty caches and no undeclared local files. Trace each required stage from input acquisition to the published table or figure. Check data revisions and splits, preprocessing, training scripts, weights, prompts, dependencies, hardware, seeds, evaluation code, and aggregation as applicable. Record missing, inaccessible, and incompatible items separately.

Report completeness by scope. A checkpoint can enable inference verification while leaving the training claim blocked. Distinguish a missing upstream artifact from a local resource or infrastructure failure. Name the smallest remedy.

### Does the implementation behave correctly on the checks performed?

Map the described algorithm and equations to the executed code path. Check known-answer examples, boundary cases, invariants, intermediate values, and negative controls. Verify that inputs influence outputs, task IDs survive conversion, and reported measurements derive from the observed run. Compare against an independent reference or official evaluator. Test the evaluator itself.

Keep the method isolated from held-out labels and the authoritative scorer. Validate raw predictions, task IDs, and complete trial counts outside the method process. A program that prints a target number without producing the required evidence fails this check. Report exactly which behaviors passed, failed, or remain untested.

### What choices affect the result?

For each discrepancy retain the paper page or table, pinned code location, effective runtime value, reason it matters, and evidence for its impact. Inspect configuration defaults, command overrides, environment variables, data transformations, conditional paths, and final aggregation. A setting present in unused code is only a lead.

| Area | Checks worth prioritizing |
| --- | --- |
| Data | Undocumented filtering, overlap between tuning and evaluation, duplicate tasks, changed splits, access to reference answers |
| Model and agent | Hidden prompt differences, extra tools or context, checkpoint selection, fallback models, retries, stopping rules, and best-of-many sampling |
| Fair comparison | Unequal tuning effort, old or weakened comparator, mismatched model versions, hardware, time limits, or inference budgets |
| Scoring | Excluded failures, conditional denominators, macro versus micro averaging, changed judge or rubric, normalization, and units |
| Systems | Warmups, cache state, concurrency, measurement boundaries, workload distribution, and excluded setup costs |

Distinguish documented, unspecified, contradictory, and unverifiable details. Also distinguish source inspection, observed runtime behavior, and measured effect. Prioritize differences that could reverse a ranking or alter the claimed mechanism. Repeat matched runs where needed. Show sensitivity ranges when several interpretations remain plausible. Do not assert causality from a configuration difference alone.

### Does the evidence support the actual assertion?

| Claim | Minimum useful test |
| --- | --- |
| A specific number | Match the full stated scope and apply a predeclared rounding, tolerance, or statistical rule. |
| A beats B | Evaluate both under comparable conditions. Report paired differences, uncertainty where applicable, and coverage. Matching A alone is insufficient. |
| Component X causes the improvement | Run a controlled removal or replacement with matched budgets. Check interacting changes. |
| Lower cost or faster execution | Define the unit of useful work and quality requirement. Include comparable accounting boundaries, hardware, repeats, and uncertainty. |
| Generalization or robustness | Test the stated range of domains, workloads, seeds, or perturbations. Highlight uncovered conditions. |

A matched score and an unsupported explanation can coexist. Failure to establish superiority can reflect inadequate power. Record inconclusive evidence separately from a contrary result. Do not infer misconduct from a mismatch.

## 3. A short report with inspectable evidence

Lead with the exact claim and one sentence explaining the result. Keep the following dimensions separate.

- **Release coverage** — complete for the tested scope, partial, unavailable, or blocked.
- **Behavioral checks** — passed, failed, or untested, with cases and artifacts.
- **Alignment** — relevant differences, their source, and measured impact when known.
- **Claim outcome** — supported within scope, contradicted within scope, inconclusive, blocked, or outside supported capability.
- **Review** — automated assessment, human reviewed, or independently rerun, with provenance.

Show reported, as-released, independently scored, and adapted results side by side only with clear scope labels. Include task counts, uncertainty, failures, deviations, and a rerun reference. Expose raw diagnostics on demand. Aggregate coverage across claims without issuing an overall honesty score.

Keep private findings private by default. For a proposed public finding, provide a minimal reproducible case, uncertainty, and a correction channel. Preserve author clarifications, independent reviews, and superseding releases as linked versions. Withdraw unsupported findings visibly. Describe observable behavior and avoid attributing intent.

## 4. Evaluating the future engine

Use independent research evaluations for scientific questions such as whether excluding failures changes a comparison or whether an undocumented setting affects a result. Keep these investigations separate from the shared software regression suite.

Measure false declarations of agreement and disagreement against independently reviewed cases. Track time to first useful finding, unresolved blockers, compute cost, and the fraction of recipes a second lab can reuse without manual edits.
