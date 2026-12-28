import numpy as np

from _load import load_solution

think = load_solution(__file__).think


def script(answers, halts, calls=None):
    """A step that plays back given answers and halting numbers.

    The state counts the steps.
    """

    def step(state):
        if calls is not None:
            calls.append(state)
        return state + 1, answers[state], halts[state]

    return step


def test_a_sure_network_answers_at_once():
    calls = []
    answer, n, cost = think(0, script([7.0, 9.0], [0.995, 1.0], calls))
    assert (answer, n, cost) == (7.0, 1, 2.0) and calls == [0]


def test_the_last_answer_gets_what_is_left():
    # Weights 0.1, 0.5 and 1 - 0.6 = 0.4, although the last number is 0.9.
    calls = []
    answer, n, cost = think(
        0, script([10.0, 20.0, 30.0, 99.0], [0.1, 0.5, 0.9, 1.0], calls)
    )
    assert (
        np.isclose(answer, 1 + 10 + 12)
        and n == 3
        and type(n) is int
        and np.isclose(cost, 3.4)
    )
    assert calls == [0, 1, 2]


def test_the_border_lies_a_little_below_one():
    halts = [0.5, 0.25, 0.125, 0.125, 1.0]
    assert think(0, script([1.0] * 5, halts), eps=0.01)[1] == 4
    assert think(0, script([1.0] * 5, halts), eps=0.125)[1] == 3
    assert think(0, script([1.0] * 5, halts), eps=0.25)[1] == 2


def test_the_weights_add_up_to_one():
    rng = np.random.default_rng(0)
    for _ in range(50):
        halts = rng.uniform(0, 0.6, size=100)
        answer, n, _ = think(0, script([5.0] * 100, halts))
        assert np.isclose(answer, 5) and sum(halts[: n - 1]) < 0.99 <= sum(halts[:n])


def test_the_limit_ends_what_never_wants_to_stop():
    calls = []
    answer, n, cost = think(0, script(list(range(50)), [0.1] * 50, calls), limit=4)
    # Weights 0.1, 0.1, 0.1 and 0.7 for the answers 0, 1, 2 and 3.
    assert (
        n == 4
        and np.isclose(answer, 0.3 + 2.1)
        and np.isclose(cost, 4.7)
        and len(calls) == 4
    )
    assert think(0, script([3.0], [0.0]), limit=1) == (3.0, 1, 2.0)


def test_answers_may_be_arrays():
    answers = [np.array([1.0, 0.0]), np.array([0.0, 1.0]), np.array([4.0, 4.0])]
    answer, _, _ = think(0, script(answers, [0.25, 0.25, 0.5]))
    assert np.allclose(answer, [2.25, 2.25])
    assert answers[0].tolist() == [1, 0] and answers[2].tolist() == [4, 4]


def test_harder_questions_take_more_steps():
    def halve(x):
        return x / 2, x / 2, float(x / 2 < 1)

    assert [think(x, halve)[1] for x in (1.0, 10.0, 1000.0)] == [1, 4, 10]
