import numpy as np
import pytest
from solution import choose, learn, update


def test_a_step_moves_the_guess_towards_what_it_says():
    Q = np.array([[1.0, 0.0], [4.0, 6.0]])
    # 2 + 0.5 * 6 = 5 is what the step says. A quarter of the way from 1 is 2.
    assert update(Q, 0, 0, 2.0, 1, False, lr=0.25, gamma=0.5) is None
    np.testing.assert_allclose(Q, [[2, 0], [4, 6]])


def test_after_the_last_step_nothing_counts():
    Q = np.array([[0.0, 0.0], [100.0, 100.0]])
    update(Q, 0, 1, 3.0, 1, True, lr=1.0, gamma=0.9)
    np.testing.assert_allclose(Q, [[0, 3], [100, 100]])


def test_staying_in_place_uses_the_old_guess():
    Q = np.array([[2.0, 8.0]])
    update(Q, 0, 1, 0.0, 0, False, lr=0.5, gamma=0.5)
    np.testing.assert_allclose(Q, [[2, 6]])


def test_without_chance_the_first_best_action_is_taken():
    Q, rng = np.array([[1.0, 5.0, 5.0]]), np.random.default_rng(0)
    assert [choose(Q, 0, 0.0, rng) for _ in range(5)] == [1] * 5
    assert type(choose(Q, 0, 0.0, rng)) is int


def test_chance_picks_every_action():
    Q, rng = np.array([[0.0, 9.0, 0.0]]), np.random.default_rng(0)
    picks = (
        np.bincount([choose(Q, 0, 0.3, rng) for _ in range(6000)], minlength=3) / 6000
    )
    np.testing.assert_allclose(picks, [0.1, 0.8, 0.1], atol=0.02)


def test_the_random_numbers_are_drawn_in_the_agreed_order():
    Q, a, b = np.zeros((1, 4)), np.random.default_rng(5), np.random.default_rng(5)
    for _ in range(50):
        want = int(b.integers(4)) if b.random() < 0.5 else 0
        assert choose(Q, 0, 0.5, a) == want


def corridor(s, a, rng):
    """States 0 to 3. To the right is a reward of 10, to the left one of 1."""
    t = s + (1 if a else -1)
    return t, {0: 1.0, 3: 10.0}.get(t, 0.0), t in (0, 3)


def test_it_finds_the_values_of_a_world_without_chance():
    Q = learn(
        corridor,
        1,
        4,
        2,
        3000,
        lr=0.2,
        gamma=0.5,
        eps=0.3,
        rng=np.random.default_rng(0),
    )
    # From 2, right gives 10. From 1, right leads there: 5. Left ends with 1.
    assert Q[2, 1] == pytest.approx(10, abs=0.01)
    assert Q[1] == pytest.approx([1, 5], abs=0.01)
    assert Q[2, 0] == pytest.approx(2.5, abs=0.05)
    np.testing.assert_array_equal(Q[[0, 3]], 0)


def test_exactly_so_many_games_are_played():
    begun = []

    def play(s, a, rng):
        begun.append(s)
        return 0, 1.0, True

    learn(play, 1, 2, 2, 7, lr=0.1, gamma=0.9, eps=0.1, rng=np.random.default_rng(0))
    assert begun == [1] * 7


def test_no_games_teach_nothing():
    Q = learn(
        corridor, 1, 4, 2, 0, lr=0.1, gamma=0.9, eps=0.1, rng=np.random.default_rng(0)
    )
    np.testing.assert_array_equal(Q, np.zeros((4, 2)))


def test_the_best_way_is_learned_although_the_player_errs():
    # The player acts at random half of the time,
    # and still learns what the best way is worth
    Q = learn(
        corridor,
        2,
        4,
        2,
        4000,
        lr=0.1,
        gamma=0.9,
        eps=0.5,
        rng=np.random.default_rng(1),
    )
    assert Q[1, 1] == pytest.approx(9.0, abs=0.05)
