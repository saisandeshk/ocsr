import tracemalloc

import numpy as np
import pytest
from solution import clip_loss, siglip_in_pieces, siglip_loss

rng = np.random.default_rng(0)


def vectors(N, D=8):
    x = rng.normal(size=(2, N, D))
    return x / np.linalg.norm(x, axis=2, keepdims=True)


def test_blind_guessing_costs_the_logarithm_of_the_batch():
    assert clip_loss(np.zeros((8, 8))) == pytest.approx(np.log(8))


def test_the_choice_is_made_in_both_directions():
    scores = np.log(np.array([[2.0, 1.0], [6.0, 3.0]]))
    # Pictures: 2/3 and 1/3. Captions: 2/8 and 3/4.
    want = -(np.log(2 / 3) + np.log(1 / 3) + np.log(1 / 4) + np.log(3 / 4)) / 4
    assert clip_loss(scores) == pytest.approx(want)
    assert clip_loss(scores.T) == pytest.approx(want)


def test_each_pair_is_a_question_of_its_own():
    scores, bias = np.array([[2.0, -1.0], [0.5, 3.0]]), -1.0
    sigma = lambda x: 1 / (1 + np.exp(-x))
    want = (
        -(
            np.log(sigma(1))
            + np.log(1 - sigma(-2))
            + np.log(1 - sigma(-0.5))
            + np.log(sigma(2))
        )
        / 2
    )
    assert siglip_loss(scores, bias) == pytest.approx(want)


def test_only_one_of_the_two_cares_about_the_level():
    scores = rng.normal(size=(5, 5))
    assert clip_loss(scores + 100) == pytest.approx(clip_loss(scores))
    assert siglip_loss(scores + 1, 0.0) != pytest.approx(siglip_loss(scores, 0.0))
    assert siglip_loss(scores + 1, 0.0) == pytest.approx(siglip_loss(scores, 1.0))


def test_large_scores_give_finite_losses():
    scores = 5000 * (2 * np.eye(3) - 1)
    assert clip_loss(scores) == pytest.approx(0.0)
    assert siglip_loss(scores, 0.0) == pytest.approx(0.0)
    assert clip_loss(-scores) == pytest.approx(10000 + np.log(2))
    assert siglip_loss(-scores, 0.0) == pytest.approx(3 * 5000)


def test_pieces_give_the_same_as_the_whole_table():
    images, texts = vectors(50)
    whole = siglip_loss(12.0 * images @ texts.T, -4.0)
    for size in (1, 7, 25, 50, 999):
        assert siglip_in_pieces(images, texts, 12.0, -4.0, size) == pytest.approx(whole)


def test_the_pieces_never_need_the_whole_table():
    images, texts = vectors(2000)
    tracemalloc.start()
    siglip_in_pieces(images, texts, 10.0, -10.0, 100)
    _, most = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    # The whole table has 32 MB
    assert most < 6e6


def test_all_results_are_plain_floats():
    images, texts = vectors(4)
    scores = images @ texts.T
    assert type(clip_loss(scores)) is type(siglip_loss(scores, 0.0)) is float
    assert type(siglip_in_pieces(images, texts, 1.0, 0.0, 2)) is float
