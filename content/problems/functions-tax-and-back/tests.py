import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
take_home, income_for = mod.take_home, mod.income_for

F = Fraction
STEPS = [(0, 0), (10_000, F(1, 5)), (50_000, F(2, 5))]


def coin_by_coin(income, steps):
    """Taxes every single unit of the income at the rate that belongs to it."""
    left = F(0)
    for unit in range(income):
        rate = [r for start, r in steps if start <= unit][-1]
        left += 1 - rate
    return left


def random_steps(rng, size):
    starts = [0] + sorted(rng.sample(range(1, size), rng.randint(0, 5)))
    return [(start, F(rng.randint(0, 19), 20)) for start in starts]


def test_the_steps_of_the_statement():
    assert take_home(60_000, STEPS) == 48_000 and take_home(8_000, STEPS) == 8_000
    assert income_for(48_000, STEPS) == 60_000 and income_for(8_000, STEPS) == 8_000


def test_nothing_earned_and_nothing_left():
    assert take_home(0, STEPS) == 0 and income_for(0, STEPS) == 0


def test_a_single_rate_for_all():
    steps = [(0, F(1, 4))]
    assert take_home(100, steps) == 75 and income_for(75, steps) == 100


def test_the_borders_belong_to_both_steps():
    assert take_home(10_000, STEPS) == 10_000 and take_home(50_000, STEPS) == 42_000
    assert income_for(10_000, STEPS) == 10_000 and income_for(42_000, STEPS) == 50_000


def test_every_unit_taxed_on_its_own_gives_the_same():
    rng = random.Random(0)
    for _ in range(60):
        steps = random_steps(rng, 120)
        income = rng.randint(0, 200)
        assert take_home(income, steps) == coin_by_coin(income, steps), (income, steps)


def test_the_two_functions_undo_each_other():
    rng = random.Random(1)
    for _ in range(300):
        steps = random_steps(rng, 1000)
        x = F(rng.randint(0, 20_000), rng.randint(1, 12))
        assert take_home(income_for(x, steps), steps) == x
        assert income_for(take_home(x, steps), steps) == x


def test_more_income_always_leaves_more():
    rng = random.Random(2)
    for _ in range(20):
        steps = random_steps(rng, 50)
        left = [take_home(x, steps) for x in range(80)]
        assert all(a < b for a, b in zip(left, left[1:]))


def test_the_results_are_exact():
    steps = [(0, 0), (1, F(1, 3)), (2, F(2, 7))]
    assert take_home(F(5, 2), steps) == F(1) + F(2, 3) + F(5, 14)
    assert income_for(2, steps) == 2 + F(1, 3) * F(7, 5)
    assert all(isinstance(x, (int, Fraction)) for x in (take_home(3, steps),
                                                        income_for(3, steps)))
