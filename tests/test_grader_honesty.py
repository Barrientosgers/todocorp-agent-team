"""B8 grader honesty test: the grader must fail the untouched starting code on every ticket
and pass every reference solution. If either breaks, the benchmark cannot be trusted."""

import pytest

from benchmark.grader import TicketResult, grade_all, load_tickets


@pytest.fixture(scope="module")
def start_results() -> list[TicketResult]:
    return grade_all("start")


@pytest.fixture(scope="module")
def reference_results() -> list[TicketResult]:
    return grade_all("reference")


def test_there_are_20_tickets_in_the_planned_levels() -> None:
    levels = [t.level for t in load_tickets()]
    assert len(levels) == 20
    assert [levels.count(n) for n in range(1, 6)] == [5, 5, 4, 3, 3]


def test_starting_code_scores_zero(start_results: list[TicketResult]) -> None:
    passed = [r.ticket for r in start_results if r.passed]
    assert passed == [], f"starting code passes: {passed}"


def test_starting_code_keeps_its_visible_tests_green(start_results: list[TicketResult]) -> None:
    broken = [r.ticket for r in start_results if r.visible_passed is False]
    assert broken == []


def test_reference_solutions_score_twenty(reference_results: list[TicketResult]) -> None:
    failed = {r.ticket: r.detail for r in reference_results if not r.passed}
    assert failed == {}
    assert len(reference_results) == 20
