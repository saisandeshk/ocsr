from fractions import Fraction

from _load import load_solution

_module = load_solution(__file__)
telescoped = _module.telescoped
gap_sum = _module.gap_sum


def by_hand(b, lag, n):
    return sum(b(k) - b(k + lag) for k in range(1, n + 1))


def test_a_lag_of_one_leaves_the_two_ends():
    # (1 - 4) + (4 - 9) + (9 - 16)
    assert telescoped(lambda k: k * k, 1, 3) == 1 - 16


def test_a_lag_of_two_leaves_two_at_each_end():
    assert telescoped(lambda k: k * k, 2, 5) == 1 + 4 - 36 - 49


def test_fewer_terms_than_the_lag():
    # (10 - 60) + (20 - 70)
    assert telescoped(lambda k: 10 * k, 5, 2) == -100
    assert telescoped(lambda k: 10 * k, 5, 0) == 0


def test_agrees_with_the_long_way():
    for lag in range(1, 7):
        for n in range(0, 15):
            assert telescoped(lambda k: k**3 - 5 * k, lag, n) == by_hand(
                lambda k: k**3 - 5 * k, lag, n
            ), (lag, n)


def test_only_the_survivors_are_asked_for():
    asked = []

    def b(k):
        asked.append(k)
        assert len(asked) <= 6, "more than 2 * lag calls"
        return Fraction(1, k)

    telescoped(b, 3, 10**9)


def test_the_sum_with_gaps_of_one():
    assert [gap_sum(n, 1) for n in range(5)] == [Fraction(n, n + 1) for n in range(5)]


def test_the_sum_with_wider_gaps_is_exact():
    for lag in (2, 3, 7):
        for n in (1, 2, 5, 40):
            got = gap_sum(n, lag)
            assert isinstance(got, Fraction)
            assert got == sum(Fraction(1, k * (k + lag)) for k in range(1, n + 1)), (
                n,
                lag,
            )


def test_a_long_sum_comes_close_to_its_limit():
    # 1/3 of 1 + 1/2 + 1/3.
    left = Fraction(11, 18) - gap_sum(1000, 3)
    assert 0 < left < Fraction(1, 1000)
