import numpy as np

from _load import load_solution

mask_tokens = load_solution(__file__).mask_tokens

IDS = np.arange(100, 300).reshape(10, 20)


def _many(mask_prob, seed=0):
    """40 000 tokens from 10 to 509. The mask is 0, so it is none of them."""
    ids = (np.arange(40_000) % 500 + 10).reshape(200, 200)
    return ids, *mask_tokens(
        ids, 0, 1000, set(), np.random.default_rng(seed), mask_prob
    )


def test_nothing_chosen_changes_nothing():
    inputs, labels = mask_tokens(IDS, 0, 1000, set(), np.random.default_rng(0), 0.0)
    assert np.array_equal(inputs, IDS)
    assert np.array_equal(labels, np.full((10, 20), -100))


def test_everything_chosen_has_every_token_as_its_label():
    inputs, labels = mask_tokens(IDS, 0, 1000, set(), np.random.default_rng(0), 1.0)
    assert inputs.shape == (10, 20)
    assert np.array_equal(labels, IDS)


def test_a_position_that_is_not_chosen_stays():
    ids, inputs, labels = _many(0.3)
    left = labels == -100
    assert np.array_equal(inputs[left], ids[left])


def test_a_label_is_always_the_original_token():
    ids, _, labels = _many(0.3)
    chosen = labels != -100
    assert np.array_equal(labels[chosen], ids[chosen])


def test_special_tokens_are_never_chosen():
    ids = np.array([[101, 5, 6, 102]] * 50)
    inputs, labels = mask_tokens(
        ids, 103, 1000, {101, 102}, np.random.default_rng(0), 1.0
    )
    assert np.array_equal(inputs[:, [0, 3]], ids[:, [0, 3]])
    assert np.all(labels[:, [0, 3]] == -100)
    assert np.array_equal(labels[:, 1:3], ids[:, 1:3])


def test_about_fifteen_percent_are_chosen():
    # 40 000 throws with p = 0.15 have a standard deviation of 0.0018.
    ids = (np.arange(40_000) % 500 + 10).reshape(200, 200)
    _, labels = mask_tokens(ids, 0, 1000, set(), np.random.default_rng(1))
    assert abs((labels != -100).mean() - 0.15) < 0.008


def test_the_shares_are_eighty_ten_and_ten():
    # The standard deviations are 0.002 and 0.0015.
    ids, inputs, _ = _many(1.0)
    masked, same = inputs == 0, inputs == ids
    assert abs(masked.mean() - 0.8) < 0.009
    assert abs(same.mean() - 0.1) < 0.007
    assert abs((~masked & ~same).mean() - 0.1) < 0.007


def test_the_shares_do_not_depend_on_how_many_are_chosen():
    ids, inputs, labels = _many(0.25)
    chosen = labels != -100
    assert abs((inputs[chosen] == 0).mean() - 0.8) < 0.02
    assert abs((inputs[chosen] == ids[chosen]).mean() - 0.1) < 0.015


def test_random_tokens_come_from_the_whole_vocabulary():
    ids, inputs, _ = _many(1.0)
    random = inputs[(inputs != 0) & (inputs != ids)]
    assert random.min() < 10
    assert random.max() in range(990, 1000)
    assert len(np.unique(random)) > 900


def test_every_row_has_blanks_of_its_own():
    _, _, labels = _many(0.5)
    chosen = labels != -100
    assert not np.array_equal(chosen[0], chosen[1])
    assert not np.array_equal(chosen[:, 0], chosen[:, 1])


def test_a_single_sentence_is_fine_too():
    inputs, labels = mask_tokens(
        np.arange(10, 30), 0, 1000, {10}, np.random.default_rng(0), 1.0
    )
    assert inputs.shape == labels.shape == (20,)
    assert inputs[0] == 10
    assert np.issubdtype(inputs.dtype, np.integer)
    assert np.issubdtype(labels.dtype, np.integer)


def test_the_same_seed_gives_the_same_blanks():
    (_, a, b), (_, c, d) = _many(0.3, seed=7), _many(0.3, seed=7)
    assert np.array_equal(a, c)
    assert np.array_equal(b, d)


def test_the_tokens_stay_as_they_were():
    ids = IDS.copy()
    mask_tokens(ids, 0, 1000, set(), np.random.default_rng(0), 1.0)
    assert np.array_equal(ids, IDS)
