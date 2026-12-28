from itertools import product

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sequence_log_prob, beam_search_decode = (
    _module.sequence_log_prob,
    _module.beam_search_decode,
)
forward = load_solution("txf-lm-full-forward-pass").full_lm_forward
init_blocks = load_solution("txf-block-stack-blocks").init_blocks
greedy_decode = load_solution("txf-lm-greedy-decoding").greedy_decode


def _model(seed=0, V=4, d=8):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(V, d)),
        init_blocks(rng, 1, d, 16, std=0.3),
        2,
        False,
        rng.normal(size=(V, d)),
    )


def _score(text, model):
    """log p by the definition, with the model asked again for every word."""
    total = 0.0
    for t in range(1, len(text)):
        mask = np.triu(np.full((t, t), -np.inf), k=1)
        z = forward(np.array([text[:t]]), *model, mask=mask)[0, -1]
        total += z[text[t]] - np.log(np.exp(z).sum())
    return total


def test_the_score_of_a_text():
    model = _model()
    for text in ([0, 1], [3, 3, 1, 0, 2], [2, 0, 0, 1]):
        got = sequence_log_prob(np.array([text]), *model)
        assert isinstance(got, float) and np.isclose(got, _score(text, model))


def test_all_texts_together_have_the_probability_one():
    model = _model(1)
    total = sum(
        np.exp(sequence_log_prob(np.array([[2, *rest]]), *model))
        for rest in product(range(4), repeat=3)
    )
    assert np.isclose(total, 1)


def test_the_first_word_does_not_count():
    assert sequence_log_prob(np.array([[3]]), *_model()) == 0


def test_a_width_of_one_is_greedy():
    for seed in range(5):
        model, ids = _model(seed, V=9), np.array([[1, 5]])
        assert np.array_equal(
            beam_search_decode(ids, *model, 5, 1), greedy_decode(ids, *model, 5)
        )


def test_a_width_without_losses_finds_the_best_text():
    # 4 words, 3 rounds: at most 16 beginnings before the last one.
    missed = 0
    for seed in range(6, 13):
        model = _model(seed)
        texts = [[2, *rest] for rest in product(range(4), repeat=3)]
        best = max(texts, key=lambda text: _score(text, model))
        got = beam_search_decode(np.array([[2]]), *model, 3, 16)
        assert got.shape == (1, 4) and got[0].tolist() == best
        missed += greedy_decode(np.array([[2]]), *model, 3)[0].tolist() != best
    assert missed > 0  # and the greedy way would not have found all of them


def test_a_narrow_search_against_plain_lists():
    # In the models 48, 78 and 79, beams that do not compete end at a worse text.
    for seed in (0, 1, 2, 48, 78, 79):
        model = _model(seed, V=7)
        beams = [([1, 4], 0.0)]
        for _ in range(4):
            longer = [
                ([*text, v], _score([*text, v], model) - _score([1, 4], model))
                for text, _ in beams
                for v in range(7)
            ]
            beams = sorted(longer, key=lambda b: -b[1])[:3]
        assert (
            beam_search_decode(np.array([[1, 4]]), *model, 4, 3)[0].tolist()
            == beams[0][0]
        )


def test_all_beams_go_through_the_model_together(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _module,
        "full_lm_forward",
        lambda *a, **k: calls.append(1) or forward(*a, **k),
        raising=False,
    )
    beam_search_decode(np.array([[1, 4]]), *_model(0, V=7), 5, 4)
    assert len(calls) <= 5


def test_huge_scores_stay_finite():
    E, blocks, heads, tied, W = _model(3)
    with np.errstate(over="raise", invalid="raise"):
        got = beam_search_decode(
            np.array([[0]]), E, blocks, heads, tied, 1000 * W, 3, 2
        )
        assert np.isfinite(sequence_log_prob(got, E, blocks, heads, tied, 1000 * W))


def test_nothing_to_add_and_nothing_changed():
    model, ids = _model(), np.array([[1, 2]])
    assert beam_search_decode(ids, *model, 0, 3).tolist() == [[1, 2]]
    beam_search_decode(ids, *model, 2, 3)
    assert ids.tolist() == [[1, 2]]
