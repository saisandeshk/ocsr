import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
causal_mask = _module.causal_mask


def test_three_positions_by_hand():
    want = [[True, False, False], [True, True, False], [True, True, True]]
    assert np.array_equal(causal_mask(3), want)


def test_a_single_position_sees_itself():
    assert np.array_equal(causal_mask(1), [[True]])


def test_the_mask_holds_booleans():
    assert causal_mask(4).dtype == bool
    assert causal_mask(4, start=2).dtype == bool


def test_the_last_two_queries_see_what_is_stored():
    want = [[True, True, True, True, False], [True, True, True, True, True]]
    assert np.array_equal(causal_mask(5, start=3), want)


def test_rows_from_start_are_rows_of_the_whole_mask():
    whole = causal_mask(7)
    assert whole.shape == (7, 7)
    for start in range(7):
        assert np.array_equal(causal_mask(7, start=start), whole[start:])


def test_a_new_token_sees_everything_so_far():
    assert np.array_equal(causal_mask(6, start=5), np.ones((1, 6), dtype=bool))


def test_no_new_token_gives_no_rows():
    assert causal_mask(4, start=4).shape == (0, 4)


def test_each_query_sees_one_key_more_than_the_last():
    assert np.array_equal(causal_mask(9, start=2).sum(axis=1), [3, 4, 5, 6, 7, 8, 9])


def test_it_compares_positions():
    tree = ast.parse(inspect.getsource(_module))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert not names & {"tril", "triu", "tri", "tril_indices", "triu_indices"}, (
        "compare the positions instead"
    )
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), "no loop is needed"
