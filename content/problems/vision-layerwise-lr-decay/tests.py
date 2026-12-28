import math

from _load import load_solution

lr_groups = load_solution(__file__).lr_groups


def close(got, want):
    return [g[1] for g in got] == [w[1] for w in want] and all(
        math.isclose(a[0], b[0]) for a, b in zip(got, want)
    )


def test_each_block_down_is_slower():
    got = lr_groups(["embed.w", "blocks.0.w", "blocks.1.w", "head.w"], 1.0, 0.1)
    assert close(
        got,
        [
            (1e-3, ["embed.w"]),
            (1e-2, ["blocks.0.w"]),
            (1e-1, ["blocks.1.w"]),
            (1.0, ["head.w"]),
        ],
    )


def test_everything_after_the_blocks_has_the_full_rate():
    got = lr_groups(["norm.b", "head.w", "blocks.0.w", "pool.query"], 0.3, 0.5)
    assert close(
        got, [(0.15, ["blocks.0.w"]), (0.3, ["norm.b", "head.w", "pool.query"])]
    )


def test_blocks_are_sorted_as_numbers():
    names = [f"blocks.{i}.w" for i in (10, 2, 0, 11, 1, 9)]
    got = lr_groups(names, 1.0, 0.9)
    assert [g[1][0] for g in got] == [f"blocks.{i}.w" for i in (0, 1, 2, 9, 10, 11)]
    assert all(
        math.isclose(lr, 0.9 ** (12 - i))
        for (lr, _), i in zip(got, (0, 1, 2, 9, 10, 11))
    )


def test_the_names_of_a_group_keep_their_order():
    names = ["blocks.0.b", "head.b", "blocks.0.a", "head.a"]
    assert [g[1] for g in lr_groups(names, 1.0, 0.5)] == [
        ["blocks.0.b", "blocks.0.a"],
        ["head.b", "head.a"],
    ]


def test_a_network_without_blocks():
    assert close(
        lr_groups(["head.w", "embed.w"], 2.0, 0.5),
        [(1.0, ["embed.w"]), (2.0, ["head.w"])],
    )
    assert lr_groups([], 1.0, 0.5) == []


def test_the_two_ends_of_the_dial():
    names = ["embed.w", "blocks.0.w", "head.w"]
    assert [lr for lr, _ in lr_groups(names, 0.1, 1.0)] == [0.1, 0.1, 0.1]
    assert [lr for lr, _ in lr_groups(names, 0.1, 0.0)] == [0.0, 0.0, 0.1]


def test_a_name_that_only_looks_like_a_block_is_none():
    got = lr_groups(["blocks.0.w", "blocks_norm.w", "embedding_scale.w"], 1.0, 0.5)
    assert close(
        got, [(0.5, ["blocks.0.w"]), (1.0, ["blocks_norm.w", "embedding_scale.w"])]
    )


def test_no_name_is_lost():
    names = ["head.w", "embed.a", "blocks.3.x.y", "blocks.1.x", "norm.g", "embed.b"]
    assert sorted(
        n for _, group in lr_groups(names, 1.0, 0.7) for n in group
    ) == sorted(names)
