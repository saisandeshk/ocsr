from _load import load_solution

_module = load_solution(__file__)
tile_map = _module.tile_map
wasted_scores = _module.wasted_scores


def by_looking(n, block_q, block_k):
    """The same, by looking at every single score."""
    rows, waste = [], 0
    for q in range(0, n, block_q):
        row = ""
        for k in range(0, n, block_k):
            seen = [
                j <= i
                for i in range(q, min(q + block_q, n))
                for j in range(k, min(k + block_k, n))
            ]
            row += "#" if all(seen) else "+" if any(seen) else "."
            waste += seen.count(False) if any(seen) else 0
        rows.append(row)
    return rows, waste


def test_square_tiles_that_fit():
    assert tile_map(8, 2, 2) == ["+...", "#+..", "##+.", "###+"]
    assert wasted_scores(8, 2, 2) == 4


def test_tiles_of_a_single_score_waste_nothing():
    assert tile_map(3, 1, 1) == ["#..", "##.", "###"]
    assert wasted_scores(3, 1, 1) == 0


def test_one_tile_for_everything_wastes_almost_half():
    assert tile_map(6, 6, 6) == ["+"]
    assert wasted_scores(6, 6, 6) == 15


def test_a_key_that_only_the_last_query_may_see():
    # The first key of the second tile is 4, and the last query of the row is 4.
    assert tile_map(5, 5, 4) == ["++"]
    assert tile_map(10, 5, 5) == ["+.", "#+"]


def test_wide_and_flat_tiles_are_different():
    assert tile_map(8, 4, 2) == ["++..", "##++"]
    assert tile_map(8, 2, 4) == ["+.", "+.", "#+", "#+"]


def test_the_last_tile_is_smaller():
    assert tile_map(7, 3, 3) == ["+..", "#+.", "###"]
    assert wasted_scores(7, 3, 3) == 6


def test_a_block_larger_than_the_text():
    assert tile_map(3, 8, 8) == ["+"] and wasted_scores(3, 8, 8) == 3
    assert tile_map(1, 8, 8) == ["#"] and wasted_scores(1, 8, 8) == 0


def test_all_small_cases_against_every_single_score():
    for n in range(1, 14):
        for block_q in range(1, 8):
            for block_k in range(1, 8):
                rows, waste = by_looking(n, block_q, block_k)
                assert tile_map(n, block_q, block_k) == rows, (n, block_q, block_k)
                assert wasted_scores(n, block_q, block_k) == waste, (
                    n,
                    block_q,
                    block_k,
                )


def test_a_long_text_wastes_little():
    assert wasted_scores(4096, 128, 128) == 4096 * 127 // 2
