import numpy as np
import pytest

from _load import load_solution

estimate = load_solution(__file__).estimate


class Source:
    """Hands out blocks of results, remembers them, and refuses to go on forever."""

    def __init__(self, draw, most=5000):
        self.draw, self.most, self.blocks = draw, most, []

    def __call__(self, rng, n):
        assert len(self.blocks) < self.most, (
            "far more blocks than it takes: the loop does not stop"
        )
        self.blocks.append(np.array(self.draw(rng, n)))
        return self.blocks[-1].copy()


def normal(mean, sd):
    return Source(lambda rng, n: mean + sd * rng.normal(size=n))


def test_one_block_by_hand():
    # The mean is 4, the variance (9 + 1 + 1 + 9) / 3.
    draw = Source(lambda rng, n: [1.0, 3.0, 5.0, 7.0])
    m, off, n = estimate(draw, 10, None, block=4)
    assert (
        m == pytest.approx(4) and off == pytest.approx((20 / 3 / 4) ** 0.5) and n == 4
    )
    assert type(m) is float and type(off) is float and type(n) is int


def test_agrees_with_all_results_kept():
    draw = normal(3, 2)
    m, off, n = estimate(draw, 0.05, np.random.default_rng(0), block=100)
    z = np.concatenate(draw.blocks)
    assert (
        n == len(z) > 500
        and m == pytest.approx(z.mean())
        and off == pytest.approx(z.std(ddof=1) / n**0.5)
    )


def test_it_stops_after_the_first_block_that_is_good_enough():
    draw = normal(-1, 1)
    _, off, n = estimate(draw, 0.04, np.random.default_rng(1), block=50)
    before = np.concatenate(draw.blocks[:-1])
    assert off <= 0.04 < before.std(ddof=1) / len(before) ** 0.5
    assert all(len(b) == 50 for b in draw.blocks) and n == 50 * len(draw.blocks)


def test_results_that_are_all_equal():
    m, off, n = estimate(Source(lambda rng, n: np.full(n, 0.1)), 1e-3, None, block=7)
    assert m == pytest.approx(0.1) and 0 <= off < 1e-6 and n == 7
    # An error that is exactly as large as allowed is good enough.
    twos = Source(lambda rng, n: np.full(n, 2.0), most=5)
    assert estimate(twos, 0, None, block=4) == (2.0, 0.0, 4)


def test_the_true_value_is_mostly_within_two_errors():
    hits = 0
    for seed in range(200):
        draw = Source(lambda rng, n: rng.random(n) ** 2)
        m, off, _ = estimate(draw, 0.02, np.random.default_rng(seed), block=20)
        hits += abs(m - 1 / 3) <= 2 * off
    assert 176 <= hits <= 199


def test_half_the_error_takes_four_times_the_work():
    draw = lambda rng, n: rng.exponential(size=n)
    n = [
        estimate(Source(draw), e, np.random.default_rng(3), block=100)[2]
        for e in (0.02, 0.01)
    ]
    assert 3.5 < n[1] / n[0] < 4.5


def test_whole_numbers_as_results():
    draw = Source(lambda rng, n: rng.integers(1, 7, size=n), most=100)
    m, off, _ = estimate(draw, 0.01, np.random.default_rng(4))
    assert abs(m - 3.5) < 0.04 and off <= 0.01
