import time
from collections import defaultdict
from itertools import product

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
collapse, ctc_loss, read = mod.collapse, mod.ctc_loss, mod.read


def text_of(path):
    kept = [s for i, s in enumerate(path) if i == 0 or s != path[i - 1]]
    return tuple(s for s in kept if s != 0)


def all_texts(scores):
    """The probability of each text, from all paths."""
    P = np.exp(scores) / np.exp(scores).sum(axis=1, keepdims=True)
    found = defaultdict(float)
    for path in product(range(P.shape[1]), repeat=len(P)):
        found[text_of(path)] += np.prod(P[np.arange(len(P)), path])
    return found


def random_scores(frames, symbols, seed, scale=1.0):
    return scale * np.random.default_rng(seed).normal(size=(frames, symbols))


def test_collapse_merges_runs_before_it_removes_blanks():
    assert collapse([3, 3, 0, 1, 1, 2]) == (3, 1, 2)
    assert collapse([0, 1, 0, 1, 1, 0]) == (1, 1)
    assert collapse([1, 1, 1]) == (1,)
    assert collapse([0, 0]) == collapse([]) == ()
    assert collapse(np.array([2, 0, 0, 2])) == (2, 2)


def test_the_loss_adds_up_all_paths():
    scores = random_scores(6, 3, seed=1)
    for text, probability in all_texts(scores).items():
        value, _ = ctc_loss(scores, text)
        assert type(value) is float
        assert np.exp(-value) == pytest.approx(probability, rel=1e-9)


def test_a_double_letter_needs_a_frame_in_between():
    scores = np.zeros((2, 2))
    value, gradient = ctc_loss(scores, (1, 1))
    assert value == np.inf and gradient.shape == (2, 2) and (gradient == 0).all()
    assert ctc_loss(np.zeros((3, 2)), (1, 1))[0] == pytest.approx(3 * np.log(2))
    assert ctc_loss(np.zeros((3, 4)), (1, 2, 3))[0] == pytest.approx(3 * np.log(4))


@pytest.mark.parametrize("text", [(), (2,), (1, 1), (1, 2, 1), (2, 2, 1)])
def test_the_gradient_agrees_with_small_changes(text):
    scores = random_scores(5, 3, seed=2)
    _, gradient = ctc_loss(scores, text)
    right = np.zeros_like(scores)
    for i in np.ndindex(scores.shape):
        up, down = scores.copy(), scores.copy()
        up[i] += 1e-5
        down[i] -= 1e-5
        right[i] = -np.log(all_texts(up)[text] / all_texts(down)[text]) / 2e-5
    np.testing.assert_allclose(gradient, right, atol=1e-8)


def test_a_long_recording_does_not_underflow():
    scores = random_scores(1000, 30, seed=3, scale=4.0)
    before = scores.copy()
    text = tuple(np.random.default_rng(4).integers(1, 30, 120))
    begin = time.thread_time()
    value, gradient = ctc_loss(scores, text)
    assert time.thread_time() - begin < 2
    assert 3000 < value < 20000 and np.isfinite(gradient).all()
    np.testing.assert_allclose(gradient.sum(axis=1), 0, atol=1e-9)
    assert (scores == before).all()


def test_gradient_descent_finds_an_alignment():
    scores = random_scores(12, 5, seed=5, scale=0.1)
    text = (3, 1, 1, 4)
    for _ in range(200):
        value, gradient = ctc_loss(scores, text)
        scores = scores - gradient
    assert value < 0.1 and collapse(scores.argmax(axis=1)) == text


def test_read_finds_the_best_text_and_not_the_best_path():
    scores = np.log([[0.6, 0.4], [0.6, 0.4]])
    assert read(scores, 10) == (1,)
    different = 0
    for seed in range(20):
        scores = random_scores(6, 3, seed)
        texts = all_texts(scores)
        best = max(texts, key=texts.get)
        assert read(scores, 1000) == best
        different += best != text_of(scores.argmax(axis=1).tolist())
    assert different > 3


def test_read_keeps_only_as_many_beginnings_as_it_may():
    scores = np.log([[0.6, 0.4], [0.6, 0.4]])
    assert read(scores, 1) == ()
    scores = np.log([[0.3, 0.4, 0.3], [0.1, 0.1, 0.8], [0.8, 0.1, 0.1]])
    assert read(scores, 1) == (1, 2)
    scores = np.log([[0.35, 0.40, 0.25], [0.05, 0.05, 0.9]])
    assert (read(scores, 1), read(scores, 3)) == ((1, 2), (2,))


def test_read_handles_a_long_recording():
    text = tuple(np.random.default_rng(6).integers(1, 8, 60))
    scores = random_scores(600, 8, seed=7, scale=0.5)
    scores[:, 0] += 5
    for i, symbol in enumerate(text):
        scores[10 * i + 4, symbol] += 12
    assert read(scores, 4) == text
