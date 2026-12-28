from collections import Counter

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
heat_map, best_scores = mod.heat_map, mod.best_scores

NONE = np.array([], dtype=int)


def test_clicks_on_different_cells():
    assert heat_map(np.array([0, 1]), np.array([2, 0]), (2, 3)).tolist() == [
        [0, 0, 1],
        [1, 0, 0],
    ]


def test_every_click_on_the_same_cell_counts():
    got = heat_map(np.array([1, 1, 1, 0]), np.array([1, 1, 1, 0]), (2, 2))
    assert got.tolist() == [[1, 0], [0, 3]] and np.issubdtype(got.dtype, np.integer)


def test_the_shape_is_kept_where_nobody_clicked():
    got = heat_map(np.array([0]), np.array([0]), (3, 5))
    assert (
        got.shape == (3, 5)
        and got.sum() == 1
        and not heat_map(NONE, NONE, (2, 4)).any()
    )
    assert heat_map(NONE, NONE, (2, 4)).shape == (2, 4)


def test_many_clicks_agree_with_a_dictionary():
    rng = np.random.default_rng(0)
    rows, columns = rng.integers(7, size=3000), rng.integers(11, size=3000)
    want = Counter(zip(rows.tolist(), columns.tolist()))
    got = heat_map(rows, columns, (7, 11))
    assert (
        all(got[r, c] == want[r, c] for r in range(7) for c in range(11))
        and got.sum() == 3000
    )


def test_the_best_game_and_not_the_last_one():
    got = best_scores(np.array([1, 0, 1, 1, 0]), np.array([4.0, 2.0, 9.0, 1.0, 1.0]), 2)
    assert got.tolist() == [2.0, 9.0]


def test_whoever_has_not_played():
    got = best_scores(np.array([1]), np.array([3.0]), 4)
    assert got.tolist() == [-np.inf, 3.0, -np.inf, -np.inf]
    assert best_scores(NONE, np.array([]), 2).tolist() == [-np.inf, -np.inf]


def test_points_below_zero():
    assert best_scores(np.array([0, 0]), np.array([-7.0, -3.0]), 1).tolist() == [-3.0]


def test_many_games_agree_with_a_search():
    rng = np.random.default_rng(1)
    players, points = rng.integers(20, size=500), rng.normal(size=500)
    copies = players.copy(), points.copy()
    got = best_scores(players, points, 20)
    assert got.tolist() == [points[players == p].max() for p in range(20)]
    assert np.array_equal(players, copies[0]) and np.array_equal(points, copies[1])
