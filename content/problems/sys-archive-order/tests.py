from itertools import product

from _load import load_solution

mod = load_solution(__file__)
link, shortest = mod.link, mod.shortest


def obj(name, defines="", needs=""):
    return (name, set(defines.split()), set(needs.split()))


NUMBERS = {
    "main.o": [obj("main.o", "main", "one")],
    "libnum.a": [obj("one.o", "one"), obj("two.o", "two"), obj("three.o", "three")],
}


def ladder(steps):
    """main needs f0 in liba.a, f0 needs f1 in libb.a, f1 needs f2 in liba.a, ..."""
    files = {"main.o": [obj("main.o", "main", "f0")], "liba.a": [], "libb.a": []}
    for i in range(steps):
        needs = f"f{i + 1}" if i + 1 < steps else ""
        files["libb.a" if i % 2 else "liba.a"].append(obj(f"{i}.o", f"f{i}", needs))
    return files


def test_an_archive_gives_only_what_is_needed():
    assert link(NUMBERS, ["main.o", "libnum.a"]) == (["main.o", "one.o"], [])


def test_a_library_that_stands_first_gives_nothing():
    assert link(NUMBERS, ["libnum.a", "main.o"]) == (["main.o"], ["one"])


def test_an_object_file_is_taken_without_being_needed():
    files = NUMBERS | {"spare.o": [obj("spare.o", "spare", "two one")]}
    line = ["spare.o", "libnum.a", "main.o"]
    assert link(files, line) == (["spare.o", "one.o", "two.o", "main.o"], [])
    assert link(files, ["spare.o"]) == (["spare.o"], ["one", "two"])


def test_members_that_need_an_earlier_member_cause_another_pass():
    files = {
        "main.o": [obj("main.o", "main", "c")],
        "lib.a": [obj("a.o", "a"), obj("b.o", "b", "a"), obj("c.o", "c", "b")],
    }
    assert link(files, ["main.o", "lib.a"]) == (["main.o", "c.o", "b.o", "a.o"], [])


def test_a_member_comes_as_a_whole_with_its_needs():
    files = {
        "main.o": [obj("main.o", "main", "push")],
        "lib.a": [obj("list.o", "push pop", "pop fail"), obj("x.o", "x", "y")],
    }
    assert link(files, ["main.o", "lib.a"]) == (["main.o", "list.o"], ["fail"])


def test_naming_an_archive_twice_does_not_take_a_member_twice():
    files = ladder(3)
    line = ["main.o", "liba.a", "libb.a", "liba.a", "liba.a"]
    assert link(files, line) == (["main.o", "0.o", "1.o", "2.o"], [])


def test_the_shortest_line_can_be_empty_or_impossible():
    files = {"main.o": [obj("main.o", "main main2", "main2")]} | {
        "lib.a": [obj("a.o", "a")]
    }
    assert shortest(files, ["main.o"], ["lib.a"]) == []
    files["main.o"] = [obj("main.o", "main", "a b")]
    assert shortest(files, ["main.o"], ["lib.a"]) is None
    assert shortest(files, ["main.o"], []) is None


def test_the_first_of_several_shortest_lines_is_returned():
    files = {"main.o": [obj("main.o", "main", "a b c")]}
    for name in "abc":
        files[f"lib{name}.a"] = [obj(f"{name}.o", name)]
    order = ["libb.a", "libc.a", "liba.a"]
    assert shortest(files, ["main.o"], order) == order


def test_the_shortest_line_agrees_with_trying_all_lines():
    files = {
        "main.o": [obj("main.o", "main", "a z")],
        "libp.a": [obj("p1.o", "a", "b"), obj("p2.o", "c", "d")],
        "libq.a": [obj("q1.o", "b", "c"), obj("q2.o", "e")],
        "libr.a": [obj("r1.o", "d z", "e"), obj("r2.o", "never", "a")],
    }
    archives = ["libr.a", "libq.a", "libp.a"]
    every = (list(c) for n in range(7) for c in product(archives, repeat=n))
    first = next(line for line in every if not link(files, ["main.o", *line])[1])
    assert shortest(files, ["main.o"], archives) == first
    assert len(first) == 4


def test_a_long_line_is_found_among_eight_archives():
    files = ladder(12)
    others = [f"lib{i}.a" for i in range(6)]
    for name in others:
        files[name] = [obj(f"{name}.o", f"unused_{name}", "f0")]
    found = shortest(files, ["main.o"], [*others, "libb.a", "liba.a"])
    assert found == ["liba.a", "libb.a"] * 6
