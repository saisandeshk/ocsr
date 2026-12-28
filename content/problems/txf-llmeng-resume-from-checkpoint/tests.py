import json

import numpy as np

from _load import load_solution

Pages = load_solution(__file__).Pages


def take(pages, count):
    return np.concatenate([next(pages) for _ in range(count)])


def stream(n, seed, epochs):
    return np.concatenate(
        [np.random.default_rng([seed, e]).permutation(n) for e in range(epochs)]
    )


def test_an_epoch_goes_through_every_row_once():
    got = take(Pages(12, 3, seed=1), 4)
    assert sorted(got.tolist()) == list(range(12)) and np.array_equal(
        got, stream(12, 1, 1)
    )


def test_each_epoch_has_an_order_of_its_own():
    got = take(Pages(8, 4, seed=2), 6).reshape(3, 8)
    assert (
        np.array_equal(got.ravel(), stream(8, 2, 3))
        and len({tuple(row) for row in got.tolist()}) > 1
    )


def test_a_batch_can_reach_into_the_next_epoch():
    pages = Pages(10, 4, seed=0)
    batches = [next(pages) for _ in range(10)]
    assert all(b.shape == (4,) for b in batches) and np.array_equal(
        np.concatenate(batches), stream(10, 0, 4)
    )


def test_a_batch_can_be_larger_than_an_epoch():
    assert np.array_equal(next(Pages(3, 8, seed=5)), stream(3, 5, 3)[:8])


def test_it_goes_on_where_the_other_one_stood():
    for steps in range(12):
        one = Pages(10, 4, seed=3)
        for _ in range(steps):
            next(one)
        two = Pages(10, 4, seed=3)
        two.load(json.loads(json.dumps(one.state())))
        assert np.array_equal(take(one, 7), take(two, 7)), f"after {steps} batches"


def test_the_state_is_two_whole_numbers():
    pages = Pages(10, 4, seed=0)
    take(pages, 3)
    state = pages.state()
    assert state == {"epoch": 1, "done": 2} and all(
        type(v) is int for v in state.values()
    )


def test_a_state_does_not_move_with_the_pages():
    pages = Pages(10, 4, seed=0)
    next(pages)
    state = pages.state()
    ahead = next(pages)
    pages.state()
    pages.load(state)
    assert np.array_equal(next(pages), ahead)


def test_one_can_go_back_to_an_earlier_epoch():
    pages = Pages(6, 5, seed=4)
    begin = pages.state()
    first = take(pages, 9)
    pages.load(begin)
    assert np.array_equal(take(pages, 9), first)


def test_another_seed_gives_other_orders():
    assert not np.array_equal(take(Pages(50, 25, 1), 2), take(Pages(50, 25, 2), 2))
