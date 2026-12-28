import tracemalloc

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
run_fused, bytes_moved = mod.run_fused, mod.bytes_moved


def test_the_steps_are_done_in_their_order():
    x = np.arange(10.0)
    assert np.array_equal(
        run_fused([lambda a: a + 1, lambda a: a * 3], x, block=3), (x + 1) * 3
    )


def test_each_number_is_seen_once_by_each_step():
    seen = [[], []]

    def spy(k):
        return lambda a: (seen[k].append(a.copy()), a + 100)[1]

    run_fused([spy(0), spy(1)], np.arange(11.0), block=4)
    assert [len(a) for a in seen[0]] == [len(a) for a in seen[1]] == [4, 4, 3]
    assert np.array_equal(np.concatenate(seen[0]), np.arange(11.0))
    assert np.array_equal(np.concatenate(seen[1]), np.arange(11.0) + 100)


def test_a_block_goes_through_all_steps_before_the_next():
    order = []
    run_fused(
        [lambda a: (order.append("a"), a)[1], lambda a: (order.append("b"), a)[1]],
        np.zeros(6),
        block=2,
    )
    assert order == ["a", "b"] * 3


def test_steps_that_work_in_place_do_not_harm_the_input():
    def negate(a):
        a *= -1
        return a

    x = np.arange(5.0)
    assert np.array_equal(run_fused([negate], x, block=2), -x) and x.tolist() == [
        0,
        1,
        2,
        3,
        4,
    ]


def test_no_steps_give_a_copy():
    x = np.arange(5.0)
    y = run_fused([], x, block=2)
    y[:] = 9
    assert x.tolist() == [0, 1, 2, 3, 4] and run_fused([np.sin], np.zeros(0)).shape == (
        0,
    )


def test_integers_give_floats():
    got = run_fused([lambda a: a / 4], np.array([1, 2, 3]))
    assert got.dtype == np.float64 and got.tolist() == [0.25, 0.5, 0.75]


def test_only_the_result_has_the_full_size():
    x = np.zeros(2_000_000)
    tracemalloc.start()
    run_fused([lambda a: a + 1, lambda a: a * 2, lambda a: a - 3], x, block=10_000)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 1.2 * x.nbytes


def test_the_bytes_of_both_ways():
    assert (
        bytes_moved(100, 5, fused=False) == 8000
        and bytes_moved(100, 5, fused=True) == 1600
    )
    assert (
        bytes_moved(100, 1, fused=False, size=4)
        == bytes_moved(100, 1, fused=True, size=4)
        == 800
    )
    assert bytes_moved(100, 0, fused=False) == bytes_moved(100, 0, fused=True) == 1600
