import random
from itertools import product

from _load import load_solution

mod = load_solution(__file__)
column, from_column, only_nand = mod.column, mod.from_column, mod.only_nand


def python(f):
    """The formula as a line of Python."""
    if isinstance(f, str):
        return f
    a, b = python(f[1]), python(f[-1])
    return {
        "not": f"(not {a})",
        "and": f"({a} and {b})",
        "or": f"({a} or {b})",
        "if": f"({b} if {a} else True)",
        "nand": f"(not {a} or not {b})",
    }[f[0]]


def by_python(f, names):
    code = compile(python(f), "formula", "eval")
    rows = product((True, False), repeat=len(names))
    return [eval(code, dict(zip(names, row))) for row in rows]


def words(f):
    return set() if isinstance(f, str) else {f[0]}.union(*map(words, f[1:]))


def letters(f):
    return {f} if isinstance(f, str) else set().union(*map(letters, f[1:]))


def random_formula(rng, names, depth):
    if depth == 0 or rng.random() < 0.1:
        return rng.choice(names)
    kind = rng.choice(["not", "and", "or", "if", "nand"])
    many = 1 if kind == "not" else 2
    return (kind, *(random_formula(rng, names, depth - 1) for _ in range(many)))


def test_each_word_has_its_table():
    names = ["P", "Q"]
    want = {"and": "TFFF", "or": "TTTF", "if": "TFTT", "nand": "FTTT"}
    for word, letters_ in want.items():
        assert column((word, "P", "Q"), names) == [c == "T" for c in letters_]
    assert column(("not", "Q"), names) == [False, True, False, True]


def test_the_last_name_changes_fastest():
    names = ["C", "A", "B"]
    assert column("C", names) == [True] * 4 + [False] * 4
    assert column("B", names) == [True, False] * 4
    assert column("A", ["A"]) == [True, False]


def test_random_formulas_agree_with_python():
    rng = random.Random(0)
    for _ in range(100):
        names = list("ABCD")[: rng.randint(1, 4)]
        f = random_formula(rng, names, 4)
        assert column(f, names) == by_python(f, names), f


def test_every_column_of_two_names_has_a_formula():
    for bits in product((True, False), repeat=4):
        f = from_column(list(bits), ["P", "Q"])
        assert by_python(f, ["P", "Q"]) == list(bits), f
        assert words(f) <= {"not", "and", "or"} and letters(f) <= {"P", "Q"}


def test_columns_of_one_name_and_of_five():
    for bits in product((True, False), repeat=2):
        assert by_python(from_column(list(bits), ["X"]), ["X"]) == list(bits)
    rng = random.Random(1)
    names = list("VWXYZ")
    for _ in range(20):
        bits = [rng.random() < 0.4 for _ in range(32)]
        assert by_python(from_column(bits, names), names) == bits


def test_every_word_becomes_nand():
    names = ["P", "Q"]
    for f in (("not", "P"), ("and", "P", "Q"), ("or", "P", "Q"), ("if", "P", "Q"),
              ("if", "Q", "P"), ("nand", "P", "Q"), "Q"):
        got = only_nand(f)
        assert words(got) <= {"nand"} and by_python(got, names) == by_python(f, names)


def test_random_formulas_become_nand():
    rng = random.Random(2)
    for _ in range(100):
        f = random_formula(rng, list("ABC"), 4)
        got = only_nand(f)
        assert words(got) <= {"nand"} and letters(got) <= set("ABC")
        assert by_python(got, list("ABC")) == by_python(f, list("ABC"))


def test_from_a_table_to_gates_of_one_kind():
    # The sum digit of three bits, as a processor needs it for adding.
    names = ["A", "B", "C"]
    odd = [sum(row) % 2 == 1 for row in product((True, False), repeat=3)]
    f = only_nand(from_column(odd, names))
    assert words(f) == {"nand"} and by_python(f, names) == odd
