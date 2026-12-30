import numpy as np

from _load import load_solution

suspicious = load_solution(__file__).suspicious

nan = np.nan
Y = np.array([0, 1] * 50)


def columns(*parts):
    return np.column_stack(parts).astype(float)


def test_a_column_that_is_the_answer():
    noise = np.random.default_rng(0).normal(size=100)
    assert suspicious(columns(noise, Y * 7), Y) == [1]


def test_a_column_that_points_the_other_way():
    noise = np.random.default_rng(0).normal(size=100)
    assert suspicious(columns(1 - Y, noise), Y) == [0]


def test_honest_columns_are_left_alone():
    rng = np.random.default_rng(1)
    X = columns(Y + rng.normal(size=100), rng.normal(size=100), np.arange(100))
    assert suspicious(X, Y) == []


def test_a_column_that_is_only_filled_in_one_case():
    rng = np.random.default_rng(2)
    filled = np.where(Y == 1, rng.normal(size=100), nan)
    empty = np.where(Y == 1, nan, rng.normal(size=100))
    assert suspicious(columns(filled, rng.normal(size=100), empty), Y) == [0, 2]


def test_a_gap_is_lower_than_every_number():
    # As the lowest value, the gap wins as many pairs as it loses.
    assert suspicious(columns([nan, 5, 1, 2]), np.array([0, 0, 1, 1])) == []


def test_gaps_at_random_say_nothing():
    rng = np.random.default_rng(3)
    x = np.where(rng.random(100) < 0.3, nan, rng.normal(size=100))
    assert suspicious(columns(x), Y) == []


def test_large_numbers_that_differ_widely():
    # 0 for no, and anything from 1 to a billion for yes: hardly any correlation,
    # and the full answer.
    x = np.where(Y == 1, 10.0 ** np.random.default_rng(4).uniform(0, 9, size=100), 0)
    assert abs(np.corrcoef(x, Y)[0, 1]) < 0.5 and suspicious(columns(x), Y) == [0]


def test_the_strongest_comes_first():
    almost = Y.astype(float)
    almost[:2] = 1 - almost[:2]  # two of a hundred are wrong
    X = columns(almost, Y, np.zeros(100), 1 - Y)
    assert suspicious(X, Y, limit=0.9) == [1, 3, 0]


def test_the_limit_can_be_chosen():
    x = Y + np.random.default_rng(5).normal(size=100)
    assert (
        suspicious(columns(x), Y, limit=0.6) == [0]
        and suspicious(columns(x), Y, limit=0.999) == []
    )


def test_a_strength_equal_to_the_limit_is_enough():
    # Three of the four pairs are in the right order.
    X, y = columns([1, 3, 2, 4]), np.array([0, 0, 1, 1])
    assert suspicious(X, y, limit=0.75) == [0] and suspicious(X, y, limit=0.76) == []


def test_plain_numbers_and_an_unchanged_table():
    X = columns(np.where(Y == 1, 1.0, nan), Y)
    before = X.copy()
    assert all(type(d) is int for d in suspicious(X, Y)) and np.array_equal(
        X, before, equal_nan=True
    )
