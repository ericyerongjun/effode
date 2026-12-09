from dataclasses import FrozenInstanceError
from itertools import product
from typing import cast

import pytest

from effode.evaluation import SuccessComparison, compare_success


def test_all_outcome_pairs_align_by_id_across_one_pass_inputs() -> None:
    ids = ["a", "b", "c", "d", "e"]
    method = [True, True, False, False, False]
    baseline = [True, False, True, False, True]
    result = compare_success(
        iter(ids),
        method=zip(ids, method, strict=True),
        baseline=zip(reversed(ids), reversed(baseline), strict=True),
    )
    assert result == SuccessComparison(5, 1, 1, 2, 1)
    assert result.method_rate == 2 / 5
    assert result.baseline_rate == 3 / 5
    assert result.difference == -1 / 5
    with pytest.raises(FrozenInstanceError):
        result.total = 0  # type: ignore[misc]


def test_paired_counts_and_symmetry_for_every_three_task_outcome() -> None:
    ids = ["a", "A", " a"]
    for values in product((False, True), repeat=6):
        left = list(zip(ids, values[:3], strict=True))
        right = list(zip(ids, values[3:], strict=True))
        forward = compare_success(ids, method=left, baseline=right)
        reverse = compare_success(ids, method=right, baseline=left)
        assert forward.method_rate == reverse.baseline_rate == sum(values[:3]) / 3
        assert forward.baseline_rate == reverse.method_rate == sum(values[3:]) / 3
        assert (
            forward.difference
            == -reverse.difference
            == (sum(values[:3]) - sum(values[3:])) / 3
        )
        assert forward.method_only == reverse.baseline_only
        assert forward.both_failed == reverse.both_failed
        assert forward.both_succeeded == reverse.both_succeeded


@pytest.mark.parametrize("ids", [[], ["a", "a"], [""], ["  "], [1], "a"])
def test_reject_invalid_population(ids: object) -> None:
    with pytest.raises(ValueError, match="expected_ids"):
        compare_success(cast(list[str], ids), method=[], baseline=[])


@pytest.mark.parametrize("side", ["method", "baseline"])
@pytest.mark.parametrize(
    ("invalid", "reason"),
    [
        ([], "missing"),
        ([("b", False)], "unexpected"),
        ([("a", True), ("a", True)], "duplicate"),
        ([("", True)], "nonempty"),
        ([(" ", True)], "nonempty"),
        ([(1, True)], "nonempty"),
        ([("a", 1)], "boolean"),
        ([("a", 0)], "boolean"),
        ([("a", None)], "boolean"),
        ([("a", "false")], "boolean"),
        ([("a",)], "pair"),
        ([("a", True, False)], "pair"),
    ],
)
def test_reject_invalid_records(side: str, invalid: object, reason: str) -> None:
    valid = [("a", True)]
    records = cast(list[tuple[str, bool]], invalid)
    with pytest.raises(ValueError, match=f"{side}.*{reason}"):
        compare_success(
            ["a"],
            method=records if side == "method" else valid,
            baseline=records if side == "baseline" else valid,
        )


@pytest.mark.parametrize(
    "counts", [(0, 0, 0, 0, 0), (2, 1, 0, 0, 0), (1, 2, -1, 0, 0), (1, True, 0, 0, 0)]
)
def test_reject_inconsistent_counts(counts: tuple[int, int, int, int, int]) -> None:
    with pytest.raises(ValueError):
        SuccessComparison(*counts)
