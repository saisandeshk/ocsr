import pytest

from _load import load_solution

mod = load_solution(__file__)
mutants, survivors = mod.mutants, mod.survivors
check_shipping = mod.check_shipping

SHIPPING = """\
def shipping(total, member):
    if total >= 50 or (member and total >= 20):
        return 0
    return 5
"""

LARGEST = """\
def largest(numbers):
    # the first one is as good as any, so begin with place 0
    best = numbers[0]
    for x in numbers:
        if x > best:
            best = x
    return best
"""


def test_each_sign_is_exchanged_once():
    assert mutants("a = b < c\n") == [(1, "a = b <= c\n")]
    assert mutants("a = b >= c\n") == [(1, "a = b > c\n")]
    assert mutants("a = b == c\nd = a != b\n") == [
        (1, "a = b != c\nd = a != b\n"),
        (2, "a = b == c\nd = a == b\n"),
    ]


def test_words_and_numbers_change_as_well():
    got = mutants("if a and b or c:\n    d = 9\n")
    assert got == [
        (1, "if a or b or c:\n    d = 9\n"),
        (1, "if a and b and c:\n    d = 9\n"),
        (2, "if a and b or c:\n    d = 10\n"),
    ]


def test_two_changes_in_one_line_make_two_mutants():
    assert mutants("a = b + b - 1") == [
        (1, "a = b - b - 1"),
        (1, "a = b + b + 1"),
        (1, "a = b + b - 2"),
    ]


def test_texts_comments_and_names_stay():
    source = 'a = "1 < 2 and 3"  # 4 + 5\nband1 = a\nx += 1.5\n\'\'\'\n7 - 8\n\'\'\'\n'
    assert mutants(source) == []
    assert mutants("") == []


def test_signs_that_only_look_alike_stay():
    source = "def f(a) -> int:\n    a += a << 2\n    return a * a\n"
    assert mutants(source) == [(2, source.replace("2", "3"))]


def test_a_weak_test_lets_mutants_live():
    def check(names):
        assert names["shipping"](100, False) == 0
        assert names["shipping"](10, False) == 5

    got = survivors(SHIPPING, check)
    changed = [text.splitlines()[line - 1].strip() for line, text in got]
    assert changed == [
        "if total > 50 or (member and total >= 20):",
        "if total >= 51 or (member and total >= 20):",
        "if total >= 50 or (member or total >= 20):",
        "if total >= 50 or (member and total > 20):",
        "if total >= 50 or (member and total >= 21):",
    ]
    assert all(line == 2 for line, _ in got)


def test_every_error_counts_as_noticed():
    # With numbers[1], a list with one number raises an IndexError.
    def check(names):
        assert names["largest"]([3]) == 3
        assert names["largest"]([1, 5, 2]) == 5

    got = survivors(LARGEST, check)
    assert [line for line, _ in got] == [5]
    # x >= best is no mistake: it gives the same result for every list.
    assert "if x >= best:" in got[0][1]


def test_an_error_while_the_program_is_read_counts_too():
    assert survivors("xs = [1, 2]\ny = xs[1]\n", lambda names: None) == [
        (1, "xs = [2, 2]\ny = xs[1]\n"),
        (1, "xs = [1, 3]\ny = xs[1]\n"),
    ]


def test_a_test_that_the_program_fails_is_no_test():
    def check(names):
        assert names["shipping"](50, False) == 5

    with pytest.raises(ValueError):
        survivors(SHIPPING, check)


def test_every_mutant_begins_with_names_of_its_own():
    seen = []

    def check(names):
        assert "left" not in names
        names["left"] = 1
        seen.append(names["n"])

    assert len(survivors("n = 1 + 1\n", check)) == 3
    assert set(seen) == {0, 2, 3}


def test_no_mutant_of_shipping_survives_your_test():
    def shipping(total, member):
        return 0 if total >= (20 if member else 50) else 5

    check_shipping({"shipping": shipping})
    alive = []
    for line, text in mutants(SHIPPING):
        names = {}
        exec(text, names)
        try:
            check_shipping(names)
        except Exception:
            continue
        alive.append(text.splitlines()[line - 1].strip())
    assert len(mutants(SHIPPING)) == 8 and alive == []
