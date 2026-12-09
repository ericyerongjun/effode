# Paired task success

For a single method, use [`evaluate`](experiments.md#score-and-report). Its optional per-task score file can supply Boolean outcomes for the paired comparison below.

Use `effode.evaluation.compare_success(expected_ids, *, method, baseline)` for equally weighted binary outcomes on a fixed set of tasks.

Supply the expected task IDs from the experiment manifest. Supply each method as an iterable of pairs containing a string task ID and a Boolean outcome. Order is irrelevant. IDs are matched exactly. Every expected ID must occur once on each side.

The function rejects empty populations, blank IDs, duplicate IDs, missing or unexpected observations, and non-Boolean outcomes. Apply the benchmark’s declared abstention and failure policy before comparison. Do not silently discard timeouts or replace missing evidence with a success or failure.

## Result

The immutable `SuccessComparison` records `total`, `both_succeeded`, `method_only`, `baseline_only`, and `both_failed`. The four outcome counts partition the population.

- `method_rate` and `baseline_rate` are fractions of all expected tasks.
- `difference` is the method rate minus the baseline rate. It equals `(method_only - baseline_only) / total`. Multiply by 100 for percentage points.

The result describes only the supplied population. The caller must verify that protocols, budgets, and scoring rules are comparable. Repeated trials, uncertainty estimates, and benchmark-specific aggregation require their own analysis.
