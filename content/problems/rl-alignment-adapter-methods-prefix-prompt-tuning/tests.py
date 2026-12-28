import numpy as np

from _load import load_solution

_module = load_solution(__file__)
prompt_tuning_augment, prefix_tuning_augment = (
    _module.prompt_tuning_augment,
    _module.prefix_tuning_augment,
)
extend_mask = _module.extend_mask
count_prompt = _module.count_trainable_parameters_prompt_tuning
count_prefix = _module.count_trainable_parameters_prefix_tuning
attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def test_learned_vectors_stand_in_front_of_the_text():
    text, prompt = np.array([[1.0, 1], [2, 2]]), np.array([[7.0, 7], [8, 8], [9, 9]])
    assert np.array_equal(
        prompt_tuning_augment(text, prompt), [[7, 7], [8, 8], [9, 9], [1, 1], [2, 2]]
    )


def test_keys_and_values_get_their_own_prefix():
    key, value = np.array([[1.0, 1], [2, 2]]), np.array([[3.0], [4]])
    k, v = prefix_tuning_augment(key, value, np.array([[8.0, 8]]), np.array([[9.0]]))
    assert np.array_equal(k, [[8, 8], [1, 1], [2, 2]])
    assert np.array_equal(v, [[9], [3], [4]])


def test_the_mask_gets_open_columns_on_the_left():
    no = -np.inf
    causal = np.array([[0, no, no], [0, 0, no], [0, 0, 0]])
    want = [[0, 0, 0, no, no], [0, 0, 0, 0, no], [0, 0, 0, 0, 0]]
    assert np.array_equal(extend_mask(causal, 2), want)


def test_every_word_sees_the_prefix_and_no_later_word():
    rng = np.random.default_rng(0)
    q, k, v = rng.normal(size=(3, 5, 4))
    k, v = prefix_tuning_augment(k, v, *rng.normal(size=(2, 2, 4)))
    output, weights = attention(
        q, k, v, extend_mask(np.triu(np.full((5, 5), -np.inf), k=1), 2)
    )
    assert output.shape == (5, 4)
    seen = np.hstack([np.ones((5, 2)), np.tril(np.ones((5, 5)))]) == 1
    assert np.array_equal(weights > 0, seen)


def test_an_empty_prefix_changes_nothing():
    k, v = np.random.default_rng(1).normal(size=(2, 3, 4))
    got = prefix_tuning_augment(k, v, np.zeros((0, 4)), np.zeros((0, 4)))
    assert np.array_equal(got[0], k) and np.array_equal(got[1], v)
    assert np.array_equal(prompt_tuning_augment(k, np.zeros((0, 4))), k)
    assert np.array_equal(extend_mask(np.zeros((3, 3)), 0), np.zeros((3, 3)))


def test_what_is_trained():
    # 20 vectors of 768 numbers.
    # In 12 layers, 20 keys and 20 values of 768 numbers each.
    assert count_prompt(20, 768) == 15_360
    assert count_prefix(12, 20, 768) == 368_640


def test_the_arrays_stay_as_they_were():
    k, v, pk, pv = np.random.default_rng(2).normal(size=(4, 3, 3))
    before = [a.copy() for a in (k, v, pk, pv)]
    prefix_tuning_augment(k, v, pk, pv)
    prompt_tuning_augment(k, pk)
    extend_mask(k, 2)[:] = 1
    assert all(np.array_equal(a, b) for a, b in zip((k, v, pk, pv), before))
