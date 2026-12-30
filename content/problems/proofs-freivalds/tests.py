import time

import numpy as np

from _load import load_solution

check_product = load_solution(__file__).check_product


class Counting:
    """A generator that counts how often it is asked."""

    def __init__(self, seed):
        self.rng, self.asked = np.random.default_rng(seed), []

    def integers(self, *args, **kwargs):
        got = self.rng.integers(*args, **kwargs)
        self.asked.append(got)
        return got


def product(A, B):
    """Exact, with the whole numbers of Python."""
    return A.astype(object) @ B.astype(object)


def accepted(A, B, C, p, rounds=1, tries=4000):
    rng = np.random.default_rng(7)
    return np.mean([check_product(A, B, C, p, rounds, rng) for _ in range(tries)])


def test_a_right_product_always_passes():
    rng = np.random.default_rng(0)
    A, B = rng.integers(-9, 10, size=(4, 3)), rng.integers(-9, 10, size=(3, 5))
    for p in (2, 3, 101, 1048573):
        assert check_product(A, B, A @ B, p, 20, rng) is True


def test_a_wrong_product_is_found_with_a_large_prime():
    rng = np.random.default_rng(1)
    A, B = rng.integers(-9, 10, size=(4, 3)), rng.integers(-9, 10, size=(3, 5))
    for i in range(4):
        for j in range(5):
            C = A @ B
            C[i, j] += 1
            assert check_product(A, B, C, 1048573, 2, rng) is False


def test_a_single_wrong_entry_is_missed_once_in_p():
    A, B = np.arange(12).reshape(4, 3), np.arange(15).reshape(3, 5)
    C = A @ B
    C[2, 4] += 1
    assert abs(accepted(A, B, C, 2) - 1 / 2) < 0.03
    assert abs(accepted(A, B, C, 5) - 1 / 5) < 0.03


def test_each_round_divides_the_error_again():
    A, B = np.arange(12).reshape(4, 3), np.arange(15).reshape(3, 5)
    C = A @ B
    C[0, 0] += 1
    assert abs(accepted(A, B, C, 2, rounds=3) - 1 / 8) < 0.02


def test_independent_mistakes_are_missed_less_often():
    A, B = np.eye(3, dtype=int), np.eye(3, dtype=int)
    assert abs(accepted(A, B, 2 * A, 2, tries=8000) - 1 / 8) < 0.015  # rank 3
    same = A + np.array([[1, 1, 0]] * 3)  # the same mistake in each row: rank 1
    assert abs(accepted(A, B, same, 2) - 1 / 2) < 0.03


def test_multiples_of_p_make_no_difference():
    A, B = np.arange(6).reshape(2, 3), np.arange(12).reshape(3, 4)
    C = A @ B + 7 * np.arange(8).reshape(2, 4)
    rng = np.random.default_rng(2)
    assert check_product(A, B, C, 7, 30, rng) is True
    assert check_product(A, B, C, 11, 30, rng) is False


def test_large_entries_do_not_overflow():
    rng = np.random.default_rng(3)
    p = 1048573
    A = rng.integers(-(2**62), 2**62, size=(6, 40))
    B = rng.integers(-(2**62), 2**62, size=(40, 5))
    C = (product(A, B) % p).astype(np.int64)
    assert check_product(A, B, C, p, 10, rng) is True
    # The same product, with a multiple of p added that makes it nearly 2**62.
    assert check_product(A, B, C + p * (2**62 // p - 1), p, 10, rng) is True
    # The longest sums that the page allows, with the largest numbers.
    A, B = np.full((2, 4096), p - 1), np.full((4096, 4096), p - 1)
    assert check_product(A, B, np.full((2, 4096), 4096), p, 2, rng) is True


def test_the_vectors_come_from_the_generator():
    A, B = np.arange(6).reshape(2, 3), np.arange(12).reshape(3, 4)
    rng = Counting(0)
    check_product(A, B, A @ B, 13, 6, rng)
    assert [np.shape(r) for r in rng.asked] == [(4,)] * 6
    assert np.max(rng.asked) < 13


def test_after_a_difference_nothing_more_is_drawn():
    A, B = np.arange(6).reshape(2, 3), np.arange(12).reshape(3, 4)
    rng = Counting(0)
    assert check_product(A, B, A @ B + 1, 1048573, 50, rng) is False
    assert len(rng.asked) == 1


def test_the_check_is_faster_than_the_product():
    n = 700
    rng = np.random.default_rng(4)
    A, B = rng.integers(0, 9, size=(2, n, n))
    C = (A.astype(float) @ B.astype(float)).astype(np.int64)
    start = time.thread_time()
    assert check_product(A, B, C, 101, 3, rng) is True
    # The product of whole numbers takes several times as long as this.
    assert time.thread_time() - start < 0.2


def test_the_matrices_stay_as_they_were():
    A, B = np.arange(-3, 3).reshape(2, 3), np.arange(12).reshape(3, 4)
    C = A @ B
    copies = A.copy(), B.copy(), C.copy()
    check_product(A, B, C, 5, 3, np.random.default_rng(0))
    assert all(np.array_equal(x, y) for x, y in zip((A, B, C), copies))
