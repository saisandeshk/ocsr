import numpy as np

from _load import load_solution

mod = load_solution(__file__)
chunk_with_atomic_blocks = mod.chunk_with_atomic_blocks


def some_blocks(seed, count=12, largest=9):
    sizes = np.random.default_rng(seed).integers(1, largest + 1, size=count)
    return [(f"block {i}", int(size)) for i, size in enumerate(sizes)]


def fewest_chunks(sizes, limit):
    # Tries all places for the last cut.
    best = [0]
    for end in range(1, len(sizes) + 1):
        starts = [s for s in range(end) if sum(sizes[s:end]) <= limit]
        best.append(1 + min(best[s] for s in starts))
    return best[-1]


def test_blocks_fill_a_chunk_up_to_the_limit():
    blocks = [("a", 4), ("b", 6), ("c", 1), ("d", 9), ("e", 1)]
    assert chunk_with_atomic_blocks(blocks, 10) == [["a", "b"], ["c", "d"], ["e"]]


def test_a_caption_that_does_not_fit_starts_a_new_chunk():
    blocks = [("text", 8), ("caption", 3), ("more text", 6)]
    assert chunk_with_atomic_blocks(blocks, 10) == [["text"], ["caption", "more text"]]


def test_a_block_that_is_too_large_stands_alone():
    blocks = [("table", 50), ("a", 1), ("b", 2), ("long table", 11), ("c", 1)]
    assert chunk_with_atomic_blocks(blocks, 10) == [
        ["table"],
        ["a", "b"],
        ["long table"],
        ["c"],
    ]


def test_no_blocks_give_no_chunks():
    assert chunk_with_atomic_blocks([], 10) == []
    assert chunk_with_atomic_blocks([("a", 3)], 10) == [["a"]]


def test_nothing_is_lost_and_the_order_stays():
    for seed in range(10):
        blocks = some_blocks(seed, count=20, largest=14)
        chunks = chunk_with_atomic_blocks(blocks, 10)
        assert [c for chunk in chunks for c in chunk] == [c for c, _ in blocks] and all(
            chunks
        )


def test_no_way_to_cut_needs_fewer_chunks():
    for seed in range(20):
        blocks = some_blocks(seed)
        chunks, size = chunk_with_atomic_blocks(blocks, 10), dict(blocks)
        assert all(sum(size[c] for c in chunk) <= 10 for chunk in chunks)
        assert len(chunks) == fewest_chunks([s for _, s in blocks], 10)


def test_equal_contents_are_kept_apart():
    blocks = [("same", 5), ("same", 5), ("same", 5)]
    assert (
        chunk_with_atomic_blocks(blocks, 10) == [["same", "same"], ["same"]]
        and len(blocks) == 3
    )
