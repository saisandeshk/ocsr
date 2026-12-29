import ast
from pathlib import Path

import pytest

from _load import load_solution

mod = load_solution(__file__)
successor, before, less = mod.successor, mod.before, mod.less
plus, times = mod.plus, mod.times

# The first 16 numbers, made here once more: each is the set of those before it.
N = []
for _ in range(16):
    N.append(frozenset(N))


def test_the_next_number_holds_all_before_it():
    assert successor(N[0]) == frozenset([frozenset()])
    for i in range(12):
        assert successor(N[i]) == N[i + 1] and len(successor(N[i])) == i + 1


def test_the_number_before_undoes_the_next_one():
    for i in range(1, 13):
        assert before(N[i]) == N[i - 1]


def test_nothing_comes_before_zero():
    with pytest.raises(ValueError):
        before(N[0])


def test_order_is_strict():
    for i in range(9):
        for j in range(9):
            assert less(N[i], N[j]) is (i < j)


def test_sums_agree_with_counting():
    for i in range(7):
        for j in range(7):
            assert plus(N[i], N[j]) == N[i + j], (i, j)


def test_products_agree_with_counting():
    for i in range(6):
        for j in range(6):
            if i * j < 16:
                assert times(N[i], N[j]) == N[i * j], (i, j)


def test_products_with_zero_and_one():
    for i in range(8):
        assert times(N[i], N[0]) == N[0] == times(N[0], N[i])
        assert times(N[i], N[1]) == N[i] == times(N[1], N[i])


def test_every_result_is_a_set_that_can_be_a_member():
    results = [successor(N[2]), before(N[2]), plus(N[2], N[3]), times(N[2], N[3])]
    assert all(type(r) is frozenset for r in results)


def test_no_whole_number_stands_in_the_program():
    tree = ast.parse(Path(mod.__file__).read_text())
    mine = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name != "show"]
    for node in (n for f in mine for n in ast.walk(f)):
        if isinstance(node, ast.Constant):
            assert not isinstance(node.value, (int, float)), "a number is written there"
        if isinstance(node, ast.Name):
            assert node.id not in {"len", "range", "sum", "int", "enumerate"}, node.id
