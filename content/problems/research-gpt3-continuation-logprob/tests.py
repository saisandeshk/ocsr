import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
continuation_logprob, best_continuation = (
    _module.continuation_logprob,
    _module.best_continuation,
)

# Three positions and four words, with a different number in every place.
P = np.array([[0.1, 0.2, 0.3, 0.4], [0.25, 0.05, 0.5, 0.2], [0.6, 0.16, 0.1, 0.14]])


def _text(*probabilities):
    """A text of two words, 0 and 1, in which word 1 follows the question word
    with these probabilities."""
    p = np.array([0.5, *probabilities])
    return np.log(np.stack([1 - p, p], axis=1)), np.array(
        [0] + [1] * len(probabilities)
    )


def test_two_tokens_after_a_question_of_one():
    # Word 2 at position 1 has 0.5, word 0 at position 2 has 0.6.
    got = continuation_logprob(np.log(P), np.array([3, 2, 0]), 1)
    assert np.isclose(got, np.log(0.5 * 0.6))


def test_the_question_does_not_count():
    for first in range(4):
        assert np.isclose(
            continuation_logprob(np.log(P), np.array([first, 1, 1]), 2), np.log(0.16)
        )


def test_from_the_first_token_on_the_whole_text_counts():
    assert np.isclose(
        continuation_logprob(np.log(P), np.array([3, 2, 0]), 0), np.log(0.4 * 0.5 * 0.6)
    )


def test_nothing_after_the_question_gives_zero():
    got = continuation_logprob(np.log(P), np.array([3, 2, 0]), 3)
    assert got == 0.0
    assert isinstance(got, float)


def test_all_texts_of_two_tokens_share_the_probability():
    # The words at positions 1 and 2 do not depend on each other here,
    # so the 16 pairs add up to 1.
    total = sum(
        np.exp(continuation_logprob(np.log(P), np.array([0, a, b]), 1))
        for a in range(4)
        for b in range(4)
    )
    assert np.isclose(total, 1)


def test_a_long_text_does_not_round_to_zero():
    # 0.1 to the power of 2000 is 0 for a float, and its logarithm is -4605.17.
    log_probs = np.full((2001, 10), np.log(0.1))
    assert np.isclose(
        continuation_logprob(log_probs, np.zeros(2001, dtype=int), 1),
        -2000 * np.log(10),
    )


def test_the_likelier_of_two_equally_long_answers():
    assert (
        best_continuation([_text(0.3, 0.4), _text(0.5, 0.6), _text(0.4, 0.4)], 1) == 1
    )


def test_a_long_answer_is_not_punished_for_its_length():
    # As a whole 0.2 against 0.15, by token 0.2 against 0.39.
    assert best_continuation([_text(0.2), _text(0.5, 0.3)], 1) == 1


def test_the_mean_is_over_the_answer_alone():
    # Both questions are three tokens long.
    # The answers have the means log 0.5 and log 0.55.
    # Divided by the length of the whole texts, 4 and 6 tokens,
    # they would be -0.17 and -0.30.
    short, long = _text(0.9, 0.9, 0.5), _text(0.9, 0.9, 0.55, 0.55, 0.55)
    assert best_continuation([short, long], 3) == 1


def test_the_first_of_equal_answers_wins():
    got = best_continuation([_text(0.2), _text(0.4), _text(0.4)], 1)
    assert got == 1
    assert isinstance(got, int)


def test_the_sum_has_no_loop():
    tree = ast.parse(inspect.getsource(continuation_logprob))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "take all numbers with one index"
    )


def test_the_arrays_stay_as_they_were():
    log_probs, tokens = np.log(P), np.array([3, 2, 0])
    continuation_logprob(log_probs, tokens, 1)
    best_continuation([(log_probs, tokens)], 1)
    assert np.array_equal(log_probs, np.log(P))
    assert np.array_equal(tokens, [3, 2, 0])
