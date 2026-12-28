import numpy as np

from _load import load_solution

_module = load_solution(__file__)
compute_output_logits, grow_vocabulary = (
    _module.compute_output_logits,
    _module.grow_vocabulary,
)


def test_the_scores_come_from_the_right_table():
    rng = np.random.default_rng(0)
    h, E, W = (
        rng.normal(size=(2, 3, 4)),
        rng.normal(size=(5, 4)),
        rng.normal(size=(5, 4)),
    )
    assert np.allclose(
        compute_output_logits(h, E, True, W), np.einsum("btd,vd->btv", h, E)
    )
    assert np.allclose(
        compute_output_logits(h, E, False, W), np.einsum("btd,vd->btv", h, W)
    )
    assert np.allclose(
        compute_output_logits(h, E, tied=True), np.einsum("btd,vd->btv", h, E)
    )


def test_new_rows_by_hand():
    E = np.array([[1.0, 2.0], [3.0, 6.0], [5.0, 1.0]])
    grown, _ = grow_vocabulary(E, E, 2)
    assert np.array_equal(grown, [[1, 2], [3, 6], [5, 1], [3, 3], [3, 3]])


def test_a_shared_table_stays_a_single_one():
    E = np.random.default_rng(1).normal(size=(6, 3))
    new_E, new_W = grow_vocabulary(E, E, 1)
    assert new_W is new_E
    new_E[6] += 1  # a training step at one end
    assert np.array_equal(new_W, new_E)


def test_two_equal_tables_stay_two():
    E = np.random.default_rng(2).normal(size=(6, 3))
    new_E, new_W = grow_vocabulary(E, E.copy(), 1)
    assert new_W is not new_E and not np.shares_memory(new_W, new_E)
    assert np.array_equal(new_W, new_E)


def test_two_tables_grow_each_with_its_own_mean():
    rng = np.random.default_rng(3)
    E, W = rng.normal(size=(5, 4)), rng.normal(size=(5, 4)) + 10
    new_E, new_W = grow_vocabulary(E, W, 3)
    assert new_E.shape == new_W.shape == (8, 4)
    assert np.allclose(new_E[5:], E.mean(axis=0)) and np.allclose(
        new_W[5:], W.mean(axis=0)
    )
    assert np.array_equal(new_E[:5], E) and np.array_equal(new_W[:5], W)


def test_a_new_word_never_wins():
    rng = np.random.default_rng(4)
    E = rng.normal(size=(9, 4))
    h = rng.normal(size=(200, 4)) * 5
    new_E, _ = grow_vocabulary(E, E, 1)
    scores = compute_output_logits(h, new_E, tied=True)
    assert np.allclose(scores[:, 9], scores[:, :9].mean(axis=1))
    assert np.all(scores.argmax(axis=1) < 9)


def test_the_old_tables_are_not_changed():
    E, W = np.arange(6.0).reshape(3, 2), np.ones((3, 2))
    new_E, new_W = grow_vocabulary(E, W, 2)
    new_E[0], new_W[0] = 100, 100
    assert np.array_equal(E, np.arange(6.0).reshape(3, 2)) and np.array_equal(
        W, np.ones((3, 2))
    )
