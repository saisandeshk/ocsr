import random

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
visible, accept = mod.visible, mod.accept


def test_a_line_sees_everything_before_it():
    tree = [(-1, "a"), (0, "b"), (1, "c")]
    got = visible(tree)
    assert got.dtype == bool and np.array_equal(
        got, np.tril(np.ones((3, 3), dtype=bool))
    )


def test_alternatives_do_not_see_each_other():
    assert np.array_equal(
        visible([(-1, "a"), (-1, "b"), (-1, "c")]), np.eye(3, dtype=bool)
    )


def test_the_mask_is_the_way_to_the_root():
    rng = random.Random(0)
    tree = [(rng.randint(-1, i - 1), f"t{i}") for i in range(40)]
    want = np.zeros((40, 40), dtype=bool)
    for i in range(40):
        j = i
        while j >= 0:
            want[i, j] = True
            j = tree[j][0]
    assert np.array_equal(visible(tree), want)


def test_a_full_draft_brings_one_token_more():
    tree = [(-1, "a"), (0, "b"), (1, "c")]
    assert accept(tree, "a", ["b", "c", "d"]) == ["a", "b", "c", "d"]


def test_the_first_difference_ends_it():
    tree = [(-1, "a"), (0, "b"), (1, "c")]
    assert accept(tree, "a", ["x", "c", "d"]) == ["a", "x"] and accept(
        tree, "z", ["b", "c", "d"]
    ) == ["z"]


def test_the_second_choice_can_save_the_draft():
    tree = [(-1, "a"), (0, "b"), (0, "c"), (2, "d")]
    assert accept(tree, "a", ["c", "?", "d", "e"]) == ["a", "c", "d", "e"]


def test_the_same_token_in_another_place_is_another_node():
    tree = [(-1, "a"), (-1, "b"), (1, "a"), (0, "a")]
    assert accept(tree, "b", ["?", "a", "x", "y"]) == ["b", "a", "x"]
    assert accept(tree, "a", ["a", "?", "x", "y"]) == ["a", "a", "y"]


def test_a_branch_below_a_wrong_node_does_not_count():
    tree = [(-1, "a"), (0, "b")]
    assert accept(tree, "b", ["b", "c"]) == ["b"]


def test_without_a_draft_there_is_one_token():
    assert accept([], "x", []) == ["x"] and visible([]).shape == (0, 0)


def test_the_text_is_what_the_large_model_writes_alone():
    rng = random.Random(1)
    for _ in range(100):
        tree, taken = [], set()
        for i in range(25):
            node = (rng.randint(-1, i - 1), rng.choice("abc"))
            node = node if node not in taken else (i - 1, "d")
            tree.append(node)
            taken.add(node)
        model = {(): rng.choice("abcd")}

        def ways(i):
            return () if i < 0 else (*ways(tree[i][0]), tree[i][1])

        after = [model.setdefault(ways(i), rng.choice("abcd")) for i in range(25)]
        got = accept(tree, model[()], after)
        text = ()
        for token in got:
            assert model[text] == token
            text += (token,)
        assert text not in {ways(i) for i in range(25)}
