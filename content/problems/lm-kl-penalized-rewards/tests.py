import numpy as np

from _load import load_solution

_module = load_solution(__file__)
kl_penalized_rewards, mean_kl = _module.kl_penalized_rewards, _module.mean_kl


def _random(B=4, T=6, seed=0):
    """logp_policy, logp_ref, final_reward, lengths."""
    rng = np.random.default_rng(seed)
    return [
        *-rng.uniform(0, 5, size=(2, B, T)),
        rng.normal(size=B),
        rng.integers(1, T + 1, size=B),
    ]


def test_one_answer_by_hand():
    # The differences are 1, 0 and -2.
    # Half of them is paid, and 10 points come at the end.
    policy, ref = np.array([[-1.0, -2, -4]]), np.array([[-2.0, -2, -2]])
    got = kl_penalized_rewards(policy, ref, np.array([10.0]), np.array([3]), 0.5)
    assert np.allclose(got, [[-0.5, 0, 11]])


def test_the_points_come_at_the_last_word_of_each_row():
    same = np.full((3, 4), -1.5)
    got = kl_penalized_rewards(
        same, same, np.array([5.0, 6, 7]), np.array([2, 4, 1]), 0.3
    )
    assert np.allclose(got, [[0, 5, 0, 0], [0, 0, 0, 6], [7, 0, 0, 0]])


def test_word_by_word_gives_the_same():
    policy, ref, points, lengths = _random()
    want = np.zeros((4, 6))
    for i in range(4):
        for t in range(lengths[i]):
            want[i, t] = -0.2 * (policy[i, t] - ref[i, t]) + (
                points[i] if t == lengths[i] - 1 else 0
            )
    assert np.allclose(kl_penalized_rewards(policy, ref, points, lengths, 0.2), want)


def test_what_stands_in_the_filler_does_not_matter():
    policy, ref, points, _ = _random(seed=1)
    lengths = np.array([2, 5, 1, 3])
    before = (
        kl_penalized_rewards(policy, ref, points, lengths, 0.2),
        mean_kl(policy, ref, lengths),
    )
    filler = np.arange(6) >= lengths[:, None]
    policy[filler], ref[filler] = -np.inf, -np.inf
    with np.errstate(invalid="ignore"):
        after = (
            kl_penalized_rewards(policy, ref, points, lengths, 0.2),
            mean_kl(policy, ref, lengths),
        )
    assert np.array_equal(after[0], before[0]) and np.all(after[0][filler] == 0)
    assert np.isclose(after[1], before[1])


def test_the_mean_counts_words_and_not_rows():
    # Three words with a difference of 1 and one word with a difference of -5.
    policy, ref = (
        np.array([[-1.0, -1, -1], [-6, 0, 0]]),
        np.array([[-2.0, -2, -2], [-1, -9, -9]]),
    )
    got = mean_kl(policy, ref, np.array([3, 1]))
    assert isinstance(got, float) and np.isclose(got, -0.5)


def test_written_words_measure_the_distance():
    # 200000 words drawn from the policy.
    # The true KL is a sum over the three words of the vocabulary.
    p, q = np.array([0.7, 0.2, 0.1]), np.array([0.4, 0.4, 0.2])
    words = np.random.default_rng(2).choice(3, size=(2, 100_000), p=p)
    got = mean_kl(np.log(p)[words], np.log(q)[words], np.array([100_000, 100_000]))
    assert np.isclose(got, (p * np.log(p / q)).sum(), atol=0.01)


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=3)
    before = [a.copy() for a in arrays]
    kl_penalized_rewards(*arrays, 0.1)
    mean_kl(arrays[0], arrays[1], arrays[3])
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
