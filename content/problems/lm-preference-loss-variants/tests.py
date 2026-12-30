import numpy as np

from _load import load_solution

_module = load_solution(__file__)
ipo_loss, simpo_loss = _module.ipo_loss, _module.simpo_loss


def _of(*numbers):
    return [np.array([float(n)]) for n in numbers]


def test_ipo_is_content_at_its_target():
    # tau = 1/4 asks for a distance of 2. The changes are 3 and 1.
    assert ipo_loss(*_of(-7, -4, -10, -5), 0.25) == 0


def test_ipo_punishes_too_little_and_too_much():
    # The distances are 0 and 5, and the target is 2.
    assert np.isclose(ipo_loss(*_of(-10, -5, -10, -5), 0.25), 4)
    assert np.isclose(ipo_loss(*_of(-5, -5, -10, -5), 0.25), 9)


def test_ipo_is_a_mean_over_the_pairs():
    pc, pr, rc, rr = np.random.default_rng(0).normal(size=(4, 6))
    got = ipo_loss(pc, pr, rc, rr, 0.4)
    assert isinstance(got, float)
    assert np.isclose(
        got,
        np.mean([(a - c - b + d - 1.25) ** 2 for a, b, c, d in zip(pc, pr, rc, rr)]),
    )


def test_contradicting_votes_meet_at_their_mean():
    # 7 of 10 votes for the first answer.
    # The best distance is 0.7 / (2 tau) - 0.3 / (2 tau).
    h = np.linspace(-6, 6, 1201)
    zero, tau = _of(0)[0], 0.1
    cost = [
        0.7 * ipo_loss(np.array([x]), zero, zero, zero, tau)
        + 0.3 * ipo_loss(zero, np.array([x]), zero, zero, tau)
        for x in h
    ]
    assert np.isclose(h[np.argmin(cost)], 0.4 / (2 * tau))


def test_simpo_by_hand():
    # Per word -1.25 and -2.1, so z = 3 * 0.85 - 1 = 1.55.
    got = simpo_loss(*_of(-5, -21), np.array([4]), np.array([10]), 3.0, 1.0)
    assert isinstance(got, float)
    assert np.isclose(got, np.log(1 + np.exp(-1.55)))


def test_the_length_does_not_count_for_simpo():
    same = simpo_loss(*_of(-10, -40), np.array([10]), np.array([40]), 5.0, 0.0)
    assert np.isclose(same, np.log(2))


def test_the_margin_is_not_scaled_by_beta():
    even = _of(-3, -3), np.array([3]), np.array([3])
    for beta in (1.0, 10.0):
        assert np.isclose(
            simpo_loss(*even[0], *even[1:], beta, 0.5), np.log(1 + np.exp(0.5))
        )


def test_large_differences_and_unchanged_inputs():
    pc, pr = np.array([-1.0, -9000]), np.array([-9000.0, -1])
    lengths = np.array([1, 1])
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        assert np.isclose(simpo_loss(pc, pr, lengths, lengths, 1.0, 0.0), 8999 / 2)
    ipo_loss(pc, pr, pc, pr, 0.5)
    assert (
        pc.tolist() == [-1, -9000]
        and pr.tolist() == [-9000, -1]
        and lengths.tolist() == [1, 1]
    )
