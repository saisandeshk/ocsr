import numpy as np

from _load import load_solution

mod = load_solution(__file__)
triplet_loss, all_triplets, semi_hard = (
    mod.triplet_loss,
    mod.all_triplets,
    mod.semi_hard,
)


def as_set(triplets):
    return {tuple(int(x) for x in t) for t in triplets}


def test_squared_distances_are_compared():
    Z = np.array([[0.0, 0.0], [1.0, 1.0], [0.0, 3.0], [1.0, 0.0]])
    assert np.isclose(triplet_loss(Z, np.array([[0, 1, 3]]), 0.5), 2 - 1 + 0.5)
    assert triplet_loss(Z, np.array([[0, 1, 2]]), 0.5) == 0
    assert np.isclose(triplet_loss(Z, np.array([[0, 1, 3], [0, 1, 2]]), 0.5), 0.75)


def test_without_triplets_there_is_no_loss():
    got = triplet_loss(np.ones((3, 2)), np.zeros((0, 3), dtype=int), 1.0)
    assert got == 0 and isinstance(got, float)


def test_all_triplets_of_a_small_batch():
    got = all_triplets(np.array([7, 3, 7]))
    assert (
        as_set(got) == {(0, 2, 1), (2, 0, 1)}
        and len(got) == 2
        and got.dtype.kind == "i"
    )


def test_the_number_of_triplets_is_right():
    labels = np.array([0, 1, 0, 2, 0, 1, 1, 0])
    want = {
        (a, p, n)
        for a in range(8)
        for p in range(8)
        for n in range(8)
        if a != p and labels[a] == labels[p] != labels[n]
    }
    got = all_triplets(labels)
    assert as_set(got) == want and len(got) == len(want)


def test_a_batch_of_strangers_has_no_triplet():
    labels = np.arange(5)
    assert all_triplets(labels).shape == (0, 3)
    assert semi_hard(
        np.random.default_rng(0).normal(size=(5, 2)), labels, 9.0
    ).shape == (0, 3)


def test_the_closest_one_behind_the_positive_is_chosen():
    # On a line: a at 0, p at 2, strangers at 1 (too close), 2.5, 2.2 and 9.
    Z, labels = (
        np.array([[0.0], [2.0], [1.0], [2.5], [2.2], [9.0]]),
        np.array([0, 0, 1, 2, 3, 4]),
    )
    got = as_set(semi_hard(Z, labels, 1.0))
    assert (0, 1, 4) in got and not any(t[:2] == (0, 1) and t[2] != 4 for t in got)
    # From 2 to 0 the distance is 4, and the next one behind it is 7 * 7 away.
    assert not any(t[:2] == (1, 0) for t in got)
    assert (1, 0, 5) in as_set(semi_hard(Z, labels, 46.0))


def test_a_negative_exactly_at_the_margin_is_left_out():
    # From 0 the distances are 1 and 9, and from 1 they are 1 and 4.
    Z, labels = np.array([[0.0], [1.0], [3.0]]), np.array([0, 0, 1])
    assert as_set(semi_hard(Z, labels, 8.0)) == {(1, 0, 2)}


def test_every_choice_has_a_loss_between_zero_and_the_margin():
    rng = np.random.default_rng(1)
    for margin in (0.2, 1.5):
        Z, labels = rng.normal(size=(15, 3)), rng.integers(0, 4, size=15)
        chosen = semi_hard(Z, labels, margin)
        d = ((Z[:, None] - Z) ** 2).sum(axis=2)
        want = set()
        for a, p in {(a, p) for a, p, _ in as_set(all_triplets(labels))}:
            behind = [
                n
                for n in range(15)
                if labels[n] != labels[a] and d[a, p] < d[a, n] < d[a, p] + margin
            ]
            if behind:
                want.add((a, p, min(behind, key=lambda n: d[a, n])))
        assert as_set(chosen) == want and len(chosen) == len(want) > 0
        assert all(0 < triplet_loss(Z, np.array([t]), margin) < margin for t in chosen)
