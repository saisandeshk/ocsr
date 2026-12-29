import numpy as np

from _load import load_solution

mod = load_solution(__file__)
table, failures, read = mod.table, mod.failures, mod.read


def by_hand(s, n):
    """The formula, bit by bit."""
    return np.array(
        [sum((s >> i & 1) * (x >> i & 1) for i in range(n)) % 2 for x in range(2**n)]
    )


def nearest(f, n):
    """The distance to each linear table, one after the other."""
    return min(np.mean(f != by_hand(s, n)) for s in range(2**n))


def exact_rate(f):
    """Over all pairs, as a loop would do it."""
    x, y = np.meshgrid(np.arange(len(f)), np.arange(len(f)))
    return np.mean((f[x] + f[y] + f[x ^ y]) % 2)


class Fixed:
    """A generator that gives numbers from a list."""

    def __init__(self, numbers):
        self.numbers = np.array(numbers)

    def integers(self, high, size):
        assert self.numbers.shape == (tuple(size) if np.ndim(size) else (size,))
        return self.numbers


def test_a_small_table_by_hand():
    # s = 5 = 101 in bits: the lowest and the highest bit of x are added.
    assert np.array_equal(table(5, 3), [0, 1, 0, 1, 1, 0, 1, 0])


def test_every_table_follows_the_formula():
    for s in range(16):
        assert np.array_equal(table(s, 4), by_hand(s, 4))


def test_a_linear_table_never_fails():
    rng = np.random.default_rng(0)
    assert all(failures(table(s, 6), 500, rng) == 0 for s in (0, 1, 37, 63))


def test_the_share_of_failures_by_hand():
    f = np.array([0, 1, 1, 1])
    # 1 and 2 lead to 3: 1 + 1 is not 1. 1 and 1 lead to 0, 0 and 3 to 3. 3 and 2: 1.
    rng = Fixed([[1, 1, 0, 3], [2, 1, 3, 2]])
    assert failures(f, 4, rng) == 0.5


def test_the_other_way_around_fails_every_time():
    f = 1 - table(9, 5)
    assert failures(f, 300, np.random.default_rng(1)) == 1.0


def test_the_failures_are_at_least_the_distance():
    rng = np.random.default_rng(2)
    for share in (0.02, 0.1, 0.3, 0.5):
        f = by_hand(rng.integers(64), 6) ^ (rng.random(64) < share)
        got = failures(f, 100_000, rng)
        assert abs(got - exact_rate(f)) < 0.01
        assert got > nearest(f, 6) - 0.01


def test_a_vote_leaves_the_entry_itself_out():
    f = table(13, 8).astype(int)
    rng = np.random.default_rng(3)
    for x in (1, 77, 255):
        damaged = f.copy()
        damaged[x] ^= 1
        got = [read(damaged, x, 9, rng) for _ in range(50)]
        assert got == [f[x]] * 50


def test_the_votes_of_a_reading_by_hand():
    f = np.array([0, 1, 1, 1])
    # x = 3. r = 1: f(2) + f(1) = 0. r = 0: f(3) + f(0) = 1. r = 2: f(1) + f(2) = 0.
    assert read(f, 3, 3, Fixed([1, 0, 2])) == 0
    assert read(f, 3, 3, Fixed([3, 0, 2])) == 1


def test_a_damaged_table_is_read_right_everywhere():
    rng = np.random.default_rng(4)
    f = table(0b1100101011, 10).astype(int)
    damaged = f ^ (rng.random(1024) < 0.1)
    assert (damaged != f).sum() > 60
    got = [read(damaged, x, 61, rng) for x in range(1024)]
    assert np.array_equal(got, f) and type(got[0]) is int


def test_the_table_stays_as_it_was():
    f = table(6, 4).astype(int)
    before = f.copy()
    failures(f, 20, np.random.default_rng(0))
    read(f, 3, 5, np.random.default_rng(0))
    assert np.array_equal(f, before)
