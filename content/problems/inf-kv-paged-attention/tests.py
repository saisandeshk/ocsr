import random

from _load import load_solution

Blocks = load_solution(__file__).Blocks


def after(total, block_size, names):
    """A memory after these tokens, and who was sent away."""
    blocks = Blocks(total, block_size)
    return blocks, [gone for name in names for gone in blocks.append(name)]


def test_a_new_block_only_when_the_last_one_is_full():
    blocks, gone = after(4, 3, "aaa")
    assert (
        blocks.tables == {"a": [0]}
        and blocks.lengths == {"a": 3}
        and blocks.free == {1, 2, 3}
    )
    blocks.append("a")
    assert blocks.tables == {"a": [0, 1]} and blocks.lengths == {"a": 4} and not gone


def test_conversations_take_turns():
    blocks, _ = after(6, 2, "abababb")
    assert blocks.tables == {"a": [0, 2], "b": [1, 3]}
    assert blocks.lengths == {"a": 3, "b": 4}


def test_freed_blocks_are_used_again_from_the_lowest():
    blocks, _ = after(5, 1, "abca")
    blocks.release("a")
    assert blocks.free == {0, 3, 4} and "a" not in blocks.lengths
    blocks.append("c")
    blocks.append("d")
    assert blocks.tables == {"b": [1], "c": [2, 0], "d": [3]}


def test_the_newest_has_to_leave():
    blocks, gone = after(3, 1, "abca")
    assert gone == ["c"] and blocks.tables == {"a": [0, 2], "b": [1]}
    assert blocks.lengths == {"a": 2, "b": 1}


def test_the_newest_leaves_even_if_it_asks_itself():
    blocks, gone = after(3, 1, "abbb")
    assert gone == ["b"]
    assert (
        blocks.tables == {"a": [0]}
        and blocks.lengths == {"a": 1}
        and blocks.free == {1, 2}
    )


def test_who_finds_no_room_at_all_sends_nobody_away():
    blocks, gone = after(2, 1, "abc")
    assert (
        gone == ["c"]
        and blocks.tables == {"a": [0], "b": [1]}
        and blocks.lengths == {"a": 1, "b": 1}
    )


def test_who_comes_back_begins_anew_and_is_the_newest():
    blocks, gone = after(3, 1, "abca")  # c is gone
    blocks.release("b")
    blocks.append("c")
    assert blocks.lengths == {"a": 2, "c": 1}
    assert blocks.append("a") == ["c"] and list(blocks.tables) == ["a"]


def test_the_oldest_alone_can_be_too_large():
    blocks, gone = after(2, 2, "aaaaa")
    assert (
        gone == ["a"]
        and not blocks.tables
        and not blocks.lengths
        and blocks.free == {0, 1}
    )


def test_no_block_is_ever_lost_or_given_twice():
    rng = random.Random(0)
    blocks, came = Blocks(12, 3), []
    for _ in range(3000):
        if blocks.tables and rng.random() < 0.03:
            name = rng.choice(list(blocks.tables))
            blocks.release(name)
            came.remove(name)
        else:
            name = rng.choice("abcdefgh")
            came += [] if name in came else [name]
            for gone in blocks.append(name):
                assert gone == came.pop()
        assert list(blocks.tables) == list(blocks.lengths) == came
        used = [b for table in blocks.tables.values() for b in table]
        assert sorted([*used, *blocks.free]) == list(range(12))
        assert all(
            len(t) == -(-blocks.lengths[n] // 3) for n, t in blocks.tables.items()
        )
