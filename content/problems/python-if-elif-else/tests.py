import math

from _load import load_solution

mod = load_solution(__file__)
rate_at, cliff_tax, tax = mod.rate_at, mod.cliff_tax, mod.tax

BRACKETS = [(0, 0.0), (10_000, 0.2), (40_000, 0.4)]
FIVE = [(0, 0.1), (100, 0.15), (250, 0.3), (1_000, 0.35), (5_000, 0.5)]


def euro_by_euro(income, brackets):
    """The same tax, slowly: each euro pays the rate of the last border
    that lies below it."""
    return sum(
        [rate for above, rate in brackets if above < euro][-1]
        for euro in range(1, income + 1)
    )


def test_the_rate_in_the_middle_of_each_bracket():
    assert [rate_at(x, BRACKETS) for x in (5_000, 25_000, 90_000)] == [0.0, 0.2, 0.4]


def test_the_border_belongs_to_the_lower_bracket():
    assert [rate_at(x, BRACKETS) for x in (10_000, 10_001, 40_000, 40_000.01)] == [
        0.0,
        0.2,
        0.2,
        0.4,
    ]


def test_an_income_of_nothing_has_the_first_rate():
    assert rate_at(0, FIVE) == 0.1 and cliff_tax(0, FIVE) == 0 and tax(0, FIVE) == 0


def test_the_cliff_takes_one_rate_for_everything():
    assert math.isclose(cliff_tax(40_000, BRACKETS), 8_000) and math.isclose(
        cliff_tax(50_000, BRACKETS), 20_000
    )


def test_each_rate_counts_only_inside_its_bracket():
    # 30,000 at 20 % and 10,000 at 40 %.
    assert math.isclose(tax(50_000, BRACKETS), 10_000) and math.isclose(
        tax(12_000, BRACKETS), 400
    )


def test_five_brackets_agree_with_a_count_euro_by_euro():
    for income in (1, 99, 100, 101, 250, 251, 999, 1_000, 4_999, 5_000, 5_001, 7_777):
        assert math.isclose(tax(income, FIVE), euro_by_euro(income, FIVE), rel_tol=1e-9)


def test_a_single_bracket_is_one_rate_for_all():
    assert math.isclose(tax(80, [(0, 0.25)]), 20) and math.isclose(
        cliff_tax(80, [(0, 0.25)]), 20
    )


def test_more_income_never_leaves_less():
    left = [x - tax(x, FIVE) for x in range(0, 6_000, 7)]
    assert all(a < b for a, b in zip(left, left[1:]))
    assert 5_001 - cliff_tax(5_001, FIVE) < 5_000 - cliff_tax(5_000, FIVE)
