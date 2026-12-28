import numpy as np

from _load import load_solution

run_decoder = load_solution(__file__).run_decoder


class _Draws:
    """Gives the numbers that it was made with, in place of random ones."""

    def __init__(self, *numbers):
        self.numbers = list(numbers)

    def random(self):
        return self.numbers.pop(0)


def plus_one(seen):
    """A model over 100 words that says the next number, and writes down what it got."""

    def step(word, state):
        seen.append((word, state))
        return np.eye(100)[word + 1], state + 1

    return step


def test_with_the_teacher_the_inputs_are_the_right_words():
    seen = []
    got = run_decoder(
        plus_one(seen), 0, 50, np.array([10, 20, 30]), 1.0, np.random.default_rng(0)
    )
    assert got.tolist() == [51, 11, 21] and np.issubdtype(got.dtype, np.integer)
    assert seen == [(50, 0), (10, 1), (20, 2)], (
        "the first input is the start, and the last target is never an input"
    )


def test_a_free_run_goes_on_from_its_own_words():
    seen = []
    got = run_decoder(
        plus_one(seen), 0, 50, np.array([10, 20, 30]), 0.0, np.random.default_rng(0)
    )
    assert got.tolist() == [51, 52, 53] and seen == [(50, 0), (51, 1), (52, 2)]


def test_the_draw_decides_for_each_step():
    draws = _Draws(0.29, 0.3, 0.9, 0.0)
    got = run_decoder(plus_one([]), 0, 50, np.array([10, 20, 30, 40, 60]), 0.3, draws)
    assert got.tolist() == [51, 11, 12, 13, 41] and not draws.numbers


def test_there_is_one_draw_less_than_steps():
    for teacher in (0.0, 1.0):
        draws = _Draws(0.5, 0.5, 0.5, 0.123)
        run_decoder(plus_one([]), 0, 1, np.array([1, 2, 3, 4]), teacher, draws)
        assert draws.numbers == [0.123]


def test_the_state_is_the_memory_of_the_model():
    # This model says the sum of everything that it has read.
    step = lambda word, state: (np.eye(50)[state + word], state + word)
    got = run_decoder(step, 0, 1, np.array([5, 7, 9]), 1.0, np.random.default_rng(0))
    assert got.tolist() == [1, 6, 13]
    assert run_decoder(
        step, 0, 1, np.array([5, 7, 9]), 0.0, np.random.default_rng(0)
    ).tolist() == [1, 2, 4]


def test_one_gap_ruins_a_free_run():
    follow = np.append(np.arange(1, 10), 0)
    follow[7] = 4
    targets = np.arange(1, 101) % 10
    step = lambda word, state: (np.eye(10)[follow[word]], state)
    right = [
        np.mean(
            run_decoder(step, None, 0, targets, p, np.random.default_rng(1)) == targets
        )
        for p in (1.0, 0.0)
    ]
    assert np.isclose(right[0], 0.9) and right[1] < 0.4


def test_of_equal_scores_the_smallest_number_is_said():
    step = lambda word, state: (np.array([1.0, 3.0, 3.0]), state)
    assert run_decoder(
        step, None, 0, np.array([2, 2]), 0.0, np.random.default_rng(0)
    ).tolist() == [1, 1]


def test_nothing_to_write_calls_nobody():
    got = run_decoder(None, None, 0, np.array([], dtype=int), 1.0, None)
    assert got.shape == (0,)
