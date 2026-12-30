import math

from _load import load_solution

mod = load_solution(__file__)
CARD = {"peak": 1000.0, "bandwidth": 100.0}


def test_adding_reads_two_and_writes_one():
    assert mod.add_vectors(10) == (10, 120)


def test_a_product_reads_two_matrices_and_writes_one():
    assert mod.multiply_matrices(10) == (2000, 1200)
    assert all(type(v) is int for v in mod.multiply_matrices(3000))


def test_the_slower_of_the_two_sets_the_time():
    assert mod.seconds((5000, 100), **CARD) == 5.0
    assert mod.seconds((1000, 700), **CARD) == 7.0
    assert mod.seconds((2500, 100), **CARD) == 2.5
    assert mod.seconds((1000, 750), **CARD) == 7.5


def test_the_share_is_full_when_the_arithmetic_decides():
    assert mod.share_of_peak((5000, 100), **CARD) == 1.0


def test_the_share_falls_when_the_memory_decides():
    assert math.isclose(mod.share_of_peak((1000, 500), **CARD), 0.2)


def test_the_share_of_a_sum_does_not_depend_on_its_size():
    got = {
        round(mod.share_of_peak(mod.add_vectors(n), **CARD), 9) for n in (1, 50, 10**6)
    }
    assert len(got) == 1


def test_a_product_reaches_the_roof_at_the_corner():
    # The corner is at 10 operations per byte, and n / 6 = 10 for n = 60.
    shares = [
        mod.share_of_peak(mod.multiply_matrices(n), **CARD) for n in (30, 60, 120)
    ]
    assert (
        math.isclose(shares[0], 0.5)
        and math.isclose(shares[1], 1)
        and math.isclose(shares[2], 1)
    )


def test_more_arithmetic_does_not_help_a_sum():
    load = mod.add_vectors(1000)
    assert (
        mod.seconds(load, 1e6, 100.0)
        == mod.seconds(load, 1e9, 100.0)
        > mod.seconds(load, 1e6, 200.0)
    )
