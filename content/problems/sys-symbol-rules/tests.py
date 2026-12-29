from itertools import permutations

from _load import load_solution

mod = load_solution(__file__)
resolve, overruns = mod.resolve, mod.overruns


def test_each_name_has_one_definition():
    files = [
        ("main.o", [("main", "T", 30), ("add", "U", 0), ("total", "U", 0)]),
        ("add.o", [("add", "T", 12), ("total", "B", 8)]),
    ]
    owner, errors = resolve(files)
    assert owner == {
        "main": ("main.o", 30),
        "add": ("add.o", 12),
        "total": ("add.o", 8),
    }
    assert errors == []


def test_two_strong_definitions_are_an_error():
    files = [
        ("a.o", [("x", "D", 4)]),
        ("b.o", [("x", "B", 4)]),
        ("c.o", [("x", "T", 9)]),
    ]
    owner, errors = resolve(files)
    assert owner == {"x": ("a.o", 4)}
    assert errors == [
        "b.o: multiple definition of x, first in a.o",
        "c.o: multiple definition of x, first in a.o",
    ]


def test_a_name_that_nobody_defines_is_an_error_only_for_a_strong_use():
    files = [
        ("a.o", [("f", "U", 0), ("maybe", "w", 0)]),
        ("b.o", [("g", "T", 5), ("f", "U", 0)]),
    ]
    owner, errors = resolve(files)
    assert owner == {"g": ("b.o", 5)}
    assert errors == ["a.o: undefined reference to f", "b.o: undefined reference to f"]


def test_strong_beats_common_beats_weak_in_every_order():
    files = [
        ("weak.o", [("x", "V", 16)]),
        ("common.o", [("x", "C", 8)]),
        ("strong.o", [("x", "D", 4)]),
    ]
    for order in permutations(files):
        assert resolve(list(order)) == ({"x": ("strong.o", 4)}, [])
    for order in permutations(files[:2]):
        assert resolve(list(order)) == ({"x": ("common.o", 8)}, [])


def test_the_first_error_names_the_strong_one_and_not_the_first_file():
    files = [
        ("w.o", [("x", "W", 3)]),
        ("a.o", [("x", "T", 4)]),
        ("b.o", [("x", "T", 5)]),
    ]
    assert resolve(files)[1] == ["b.o: multiple definition of x, first in a.o"]


def test_the_first_weak_and_the_largest_common_definition_win():
    weak = [("a.o", [("f", "W", 3)]), ("b.o", [("f", "W", 30)])]
    assert resolve(weak)[0] == {"f": ("a.o", 3)}
    assert resolve(weak[::-1])[0] == {"f": ("b.o", 30)}
    sizes = [4, 8, 2, 8]
    common = [(f"{i}.o", [("x", "C", n)]) for i, n in enumerate(sizes)]
    assert resolve(common) == ({"x": ("1.o", 8)}, [])


def test_private_symbols_neither_clash_nor_help():
    files = [
        ("a.o", [("step", "t", 5), ("n", "b", 4)]),
        ("b.o", [("step", "t", 6), ("n", "D", 4)]),
        ("c.o", [("step", "U", 0), ("n", "U", 0)]),
    ]
    owner, errors = resolve(files)
    assert owner == {"n": ("b.o", 4)}
    assert errors == ["c.o: undefined reference to step"]


def test_errors_of_both_kinds_come_in_their_order():
    files = [
        ("a.o", [("p", "U", 0), ("x", "D", 4), ("y", "D", 4)]),
        ("b.o", [("y", "B", 4), ("q", "U", 0), ("x", "D", 4)]),
    ]
    assert resolve(files)[1] == [
        "b.o: multiple definition of y, first in a.o",
        "b.o: multiple definition of x, first in a.o",
        "a.o: undefined reference to p",
        "b.o: undefined reference to q",
    ]


def test_overruns_finds_the_files_with_a_larger_variable():
    files = [
        ("a.o", [("x", "C", 8), ("y", "C", 4), ("buf", "V", 64), ("f", "W", 200)]),
        ("b.o", [("x", "D", 4), ("y", "D", 8), ("buf", "D", 16), ("f", "T", 20)]),
        ("c.o", [("x", "C", 2), ("buf", "C", 32), ("z", "V", 8)]),
    ]
    assert overruns(files) == [
        ("a.o", "x", 8, 4),
        ("a.o", "buf", 64, 16),
        ("c.o", "buf", 32, 16),
    ]
    assert overruns(files[:1]) == []


def test_two_weak_variables_can_overrun_each_other():
    files = [("a.o", [("x", "V", 4)]), ("b.o", [("x", "V", 8)])]
    assert overruns(files) == [("b.o", "x", 8, 4)]
    assert overruns(files[::-1]) == []
