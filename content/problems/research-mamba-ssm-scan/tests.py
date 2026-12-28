import numpy as np

from _load import load_solution

_module = load_solution(__file__)
ssm_scan, combine, scan_by_doubling = (
    _module.ssm_scan,
    _module.combine,
    _module.scan_by_doubling,
)


def _random(*shape, seed=0):
    rng = np.random.default_rng(seed)
    return rng.uniform(-1, 1, size=shape), rng.normal(size=shape)


def test_states_by_hand():
    # Half of the state is lost with each word, and the input counts double.
    assert np.allclose(ssm_scan(0.5, 2.0, [4.0, 0.0, 1.0]), [8, 4, 4])


def test_a_number_for_each_word():
    # 1 * 2 = 2, then 3 * 2 + 0 = 6, then 0 * 6 + 5 * 1 = 5:
    # the last word wipes out the state.
    assert np.allclose(
        ssm_scan([0.5, 3.0, 0.0], [1.0, 0.0, 5.0], [2.0, 9.0, 1.0]), [2, 6, 5]
    )


def test_two_steps_in_one():
    # h -> 2 h + 3, then h -> 5 h + 7. Together: 10 h + 22.
    assert combine((2.0, 3.0), (5.0, 7.0)) == (10, 22)
    a, u = combine(
        (np.array([2.0, 1.0]), np.array([3.0, 0.0])),
        (np.array([5.0, 1.0]), np.array([7.0, 4.0])),
    )
    assert np.allclose(a, [10, 1]) and np.allclose(u, [22, 4])


def test_the_grouping_does_not_matter():
    one, two, three = [(a, u) for a, u in zip(*_random(3))]
    assert np.allclose(
        combine(combine(one, two), three), combine(one, combine(two, three))
    )


def test_four_words_by_hand():
    got = scan_by_doubling(
        np.array([1.0, 2.0, 3.0, 4.0]), np.array([1.0, 1.0, 1.0, 1.0])
    )
    # 1, then 2 * 1 + 1 = 3, then 3 * 3 + 1 = 10, then 4 * 10 + 1 = 41.
    assert np.allclose(got, [1, 3, 10, 41])


def test_both_ways_agree_for_every_length():
    for T in (1, 2, 3, 5, 8, 9, 100):
        a, u = _random(T, seed=T)
        assert np.allclose(scan_by_doubling(a, u), ssm_scan(a, 1.0, u))


def test_many_states_side_by_side():
    a, u = _random(7, 2, 3, seed=1)
    got = scan_by_doubling(a, u)
    assert got.shape == (7, 2, 3)
    for place in np.ndindex(2, 3):
        assert np.allclose(got[:, *place], ssm_scan(a[:, *place], 1.0, u[:, *place]))


def test_a_thousand_words_take_ten_rounds():
    calls, original = [], _module.combine

    def counting(first, second):
        calls.append(np.shape(first[0]))
        return original(first, second)

    _module.combine = counting
    try:
        scan_by_doubling(*_random(1000, seed=2))
        assert 1 <= len(calls) <= 10, f"{len(calls)} calls of combine for 1000 words"
        calls.clear()
        scan_by_doubling(*_random(8, seed=2))
        assert len(calls) == 3
    finally:
        _module.combine = original


def test_the_arrays_stay_as_they_were():
    a, u = _random(9, seed=3)
    before = a.copy(), u.copy()
    scan_by_doubling(a, u)
    assert np.array_equal(a, before[0]) and np.array_equal(u, before[1])
