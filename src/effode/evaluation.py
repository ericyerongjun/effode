"""Descriptive comparisons over a fixed set of paired observations."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SuccessComparison:
    """Paired binary outcomes for the supplied population, with rates in fractions."""

    total: int
    both_succeeded: int
    method_only: int
    baseline_only: int
    both_failed: int

    def __post_init__(self) -> None:
        counts = (
            self.both_succeeded,
            self.method_only,
            self.baseline_only,
            self.both_failed,
        )
        if any(type(n) is not int or n < 0 for n in (self.total, *counts)):
            raise ValueError("Counts must be nonnegative integers")
        if self.total == 0 or sum(counts) != self.total:
            raise ValueError("Outcome counts must sum to a positive total")

    @property
    def method_rate(self) -> float:
        """Fraction of all expected tasks on which the method succeeded."""
        return (self.both_succeeded + self.method_only) / self.total

    @property
    def baseline_rate(self) -> float:
        """Fraction of all expected tasks on which the baseline succeeded."""
        return (self.both_succeeded + self.baseline_only) / self.total

    @property
    def difference(self) -> float:
        """Method success rate minus baseline success rate, on a scale of -1 to 1."""
        return (self.method_only - self.baseline_only) / self.total


def _validate_id(task_id: str, source: str) -> None:
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError(f"{source} requires nonempty string IDs")


def _outcomes(
    records: Iterable[tuple[str, bool]], expected: set[str], source: str
) -> dict[str, bool]:
    outcomes: dict[str, bool] = {}
    for position, record in enumerate(records, start=1):
        if not isinstance(record, (tuple, list)) or len(record) != 2:
            raise ValueError(
                f"{source} record {position} must be an (ID, success) pair"
            )
        task_id, success = record
        _validate_id(task_id, source)
        if task_id not in expected:
            raise ValueError(f"{source} has unexpected ID {task_id!r}")
        if task_id in outcomes:
            raise ValueError(f"{source} has duplicate ID {task_id!r}")
        if not isinstance(success, bool):
            raise ValueError(f"{source} requires a boolean outcome for ID {task_id!r}")
        outcomes[task_id] = success
    if len(outcomes) != len(expected):
        missing = min(key for key in expected if key not in outcomes)
        raise ValueError(
            f"{source} is missing {len(expected) - len(outcomes)} ID(s), including {missing!r}"
        )
    return outcomes


def compare_success(
    expected_ids: Iterable[str],
    *,
    method: Iterable[tuple[str, bool]],
    baseline: Iterable[tuple[str, bool]],
) -> SuccessComparison:
    """Compare equally weighted task outcomes by exact ID, independent of row order.

    Each side must supply one boolean outcome for every expected ID. Decide how
    to score abstentions and failures under the task protocol before calling.
    Missing observations are invalid. Rates describe only the supplied tasks.

    Raises:
        ValueError: If the population is empty, IDs are invalid or repeated,
            coverage differs, or a record lacks a boolean outcome.
    """
    if isinstance(expected_ids, str):
        raise ValueError("expected_ids requires an iterable of individual task IDs")
    expected: set[str] = set()
    for task_id in expected_ids:
        _validate_id(task_id, "expected_ids")
        if task_id in expected:
            raise ValueError(f"expected_ids has duplicate ID {task_id!r}")
        expected.add(task_id)
    if not expected:
        raise ValueError("expected_ids must contain at least one ID")

    methods = _outcomes(method, expected, "method")
    baselines = _outcomes(baseline, expected, "baseline")
    both_succeeded = method_only = baseline_only = both_failed = 0
    for task_id in expected:
        if methods[task_id] and baselines[task_id]:
            both_succeeded += 1
        elif methods[task_id]:
            method_only += 1
        elif baselines[task_id]:
            baseline_only += 1
        else:
            both_failed += 1
    return SuccessComparison(
        total=len(expected),
        both_succeeded=both_succeeded,
        method_only=method_only,
        baseline_only=baseline_only,
        both_failed=both_failed,
    )
