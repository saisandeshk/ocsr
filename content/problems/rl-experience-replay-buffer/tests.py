import time

import numpy as np

from _load import load_solution

Replay = load_solution(__file__).Replay


def fill(buffer, lengths):
    """Plays games of these lengths.

    State number n of all has the value n + 1, and the action and reward tell it too.
    """
    steps, n = [], 0
    for length in lengths:
        for i in range(length):
            last = i == length - 1
            buffer.add(np.full((2, 3), n + 1), n % 4, (n + 1) / 2, last)
            steps.append((n + 1, 0 if last else n + 2, last))
            n += 1
    return steps


def drawn(buffer, n=3000, seed=0):
    b = buffer.sample(n, np.random.default_rng(seed))
    return b, {
        (int(s[0, 0]), int(t[0, 0]), bool(d))
        for s, t, d in zip(b["state"], b["next_state"], b["done"])
    }


def test_the_newest_step_waits_for_the_state_after_it():
    buffer = Replay(10, (), np.float32)
    seen = [len(buffer)]
    for done in (False, False, True, False):
        buffer.add(1.0, 0, 0.0, done)
        seen.append(len(buffer))
    assert seen == [0, 0, 1, 3, 3]


def test_a_sample_has_all_shapes_and_types():
    buffer = Replay(10, (2, 3), np.uint8)
    fill(buffer, [4])
    batch = buffer.sample(7, np.random.default_rng(0))
    assert set(batch) == {"state", "next_state", "action", "reward", "done"}
    assert batch["state"].shape == batch["next_state"].shape == (7, 2, 3)
    assert batch["action"].shape == batch["reward"].shape == batch["done"].shape == (7,)
    types = [
        batch[k].dtype for k in ("state", "next_state", "action", "reward", "done")
    ]
    assert types == [np.uint8, np.uint8, np.int64, np.float32, bool]


def test_everything_of_a_step_stays_together():
    buffer = Replay(8, (2, 3), np.int64)
    fill(buffer, [3, 5, 6])
    batch, _ = drawn(buffer)
    number = batch["state"][:, 0, 0]
    assert (batch["state"] == number[:, None, None]).all()
    np.testing.assert_array_equal(batch["action"], (number - 1) % 4)
    np.testing.assert_allclose(batch["reward"], number / 2)


def test_after_the_end_of_a_game_comes_nothing():
    buffer = Replay(20, (2, 3), np.int64)
    steps = fill(buffer, [2, 3, 1])
    assert len(buffer) == 6 and drawn(buffer)[1] == set(steps)


def test_the_oldest_steps_are_overwritten():
    for lengths in ([3, 4], [5, 5, 2], [1] * 13, [30]):
        buffer = Replay(5, (2, 3), np.int64)
        steps = fill(buffer, lengths)
        assert len(buffer) == 5 and drawn(buffer)[1] == set(steps[-5:])


def test_the_ring_never_joins_the_newest_with_the_oldest():
    buffer = Replay(5, (2, 3), np.int64)
    steps = fill(buffer, [30])
    for n in range(31, 45):
        buffer.add(np.full((2, 3), n), 0, 0.0, False)
        steps[-1] = (n - 1, 0, True) if n == 31 else steps[-1]
        steps.append((n, n + 1, False))
        assert len(buffer) == 4 and drawn(buffer)[1] == set(steps[-5:-1])


def test_all_steps_are_equally_likely():
    buffer = Replay(6, (2, 3), np.int64)
    fill(buffer, [4, 4])
    batch, _ = drawn(buffer, n=30_000)
    share = np.bincount(batch["state"][:, 0, 0], minlength=9) / 30_000
    np.testing.assert_allclose(share[3:], 1 / 6, atol=0.01)


def test_a_sample_does_not_change_later():
    buffer = Replay(3, (2, 3), np.int64)
    fill(buffer, [3])
    batch = buffer.sample(20, np.random.default_rng(0))
    before = {k: v.copy() for k, v in batch.items()}
    fill(buffer, [9, 9])
    assert all(np.array_equal(batch[k], before[k]) for k in batch)


def test_a_large_buffer_is_as_fast_as_a_small_one():
    buffer, rng = Replay(300_000, (), np.int64), np.random.default_rng(0)
    for i in range(1000):
        buffer.add(i, 0, 0.0, False)
    buffer.sample(32, rng)
    start = time.thread_time()
    for i in range(1000):
        buffer.add(i, 0, 0.0, False)
        buffer.sample(32, rng)
    assert time.thread_time() - start < 1.0
