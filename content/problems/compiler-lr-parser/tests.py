import copy
import time
from itertools import product

import pytest

from _load import load_solution

mod = load_solution(__file__)
first, build, parse, conflict = mod.first, mod.build, mod.parse, mod.conflict

SUMS = {
    "sum": [("sum", "+", "product"), ("product",)],
    "product": [("product", "*", "atom"), ("atom",)],
    "atom": [("n",), ("(", "sum", ")")],
}
LISTS = {
    "list": [("[", "items", "]")],
    "items": [(), ("item", "more")],
    "more": [(), (",", "item", "more")],
    "item": [("x",), ("list",)],
}
HOLES = {"s": [("a", "s", "b"), ("t", "u")], "t": [(), ("c",)], "u": [(), ("d", "u")]}
FOUR = {
    "s": [("a", "e", "c"), ("a", "f", "d"), ("b", "f", "c"), ("b", "e", "d")],
    "e": [("x",)],
    "f": [("x",)],
}
IFS = {"do": [("if", "x", "do"), ("if", "x", "do", "else", "do"), ("y",)]}


def sentences(grammar, start, longest):
    """All texts of the grammar with at most this many words, by brute force."""
    found = {name: set() for name in grammar}
    before = None
    while before != (before := sum(map(len, found.values()))):
        for name, bodies in grammar.items():
            for body in bodies:
                texts = {()}
                for symbol in body:
                    ends = found[symbol] if symbol in grammar else {(symbol,)}
                    texts = {
                        t + e for t in texts for e in ends if len(t + e) <= longest
                    }
                found[name] |= texts
    return found[start]


def words_of(tree):
    return (
        [tree] if isinstance(tree, str) else [w for c in tree[1:] for w in words_of(c)]
    )


def follows_the_rules(tree, grammar):
    if isinstance(tree, str):
        return tree not in grammar
    body = tuple(c if isinstance(c, str) else c[0] for c in tree[1:])
    return body in grammar[tree[0]] and all(
        follows_the_rules(c, grammar) for c in tree[1:]
    )


def test_first_words_with_rules_that_begin_with_themselves():
    before = copy.deepcopy(SUMS)
    assert first(SUMS) == dict.fromkeys(("sum", "product", "atom"), {"n", "("})
    assert SUMS == before
    assert first(IFS) == {"do": {"if", "y"}}


def test_first_words_look_behind_what_can_be_empty():
    assert first(LISTS) == {
        "list": {"["},
        "items": {"", "x", "["},
        "more": {"", ","},
        "item": {"x", "["},
    }
    grammar = {"a": [("b", "c", "z")], "b": [(), ("b", "q")], "c": [(), ("p", "a")]}
    assert first(grammar) == {"a": {"q", "p", "z"}, "b": {"", "q"}, "c": {"", "p"}}
    assert first({"a": [("b", "b")], "b": [("w",), ()]})["a"] == {"w", ""}


def test_two_grammars_whose_states_are_known():
    assert len(build({"s": [("c", "c")], "c": [("x", "c"), ("y",)]}, "s")) == 10
    assert len(build(SUMS, "sum")) == 22


def test_products_before_sums_and_from_the_left():
    table = build(SUMS, "sum")
    n = ("atom", "n")
    alone = ("sum", ("product", n))
    assert parse(table, ["n"]) == alone
    assert parse(table, "n + n * n".split()) == (
        "sum", alone, "+", ("product", ("product", n), "*", n)
    )  # fmt: skip
    three = parse(table, "n + n + n".split())
    assert three[1] == parse(table, "n + n".split()) and three[3] == ("product", n)


def test_the_first_wrong_word_and_what_would_have_been_right():
    table = build(SUMS, "sum")
    for text, place, right in (
        ("n + ( n * ) n", 5, ["(", "n"]),
        ("n n", 1, ["$", "*", "+"]),
        ("( n", 2, [")", "*", "+"]),
        ("n )", 1, ["$", "*", "+"]),
        ("", 0, ["(", "n"]),
    ):
        with pytest.raises(mod.WrongWord) as wrong:
            parse(table, text.split())
        assert wrong.value.args == (place, right)


@pytest.mark.parametrize(
    "grammar, start, longest", [(LISTS, "list", 10), (HOLES, "s", 10), (FOUR, "s", 5)]
)
def test_exactly_the_texts_of_the_grammar_are_accepted(grammar, start, longest):
    table = build(grammar, start)
    assert conflict(table) is None
    right = sentences(grammar, start, longest)
    known = sorted(
        {s for bodies in grammar.values() for b in bodies for s in b} - {*grammar}
    )
    begins = {text[:i] for text in right for i in range(len(text) + 1)}
    for length in range(5):
        for text in product(known, repeat=length):
            if text in right:
                tree = parse(table, list(text))
                assert words_of(tree) == list(text) and tree[0] == start
                assert follows_the_rules(tree, grammar)
                continue
            with pytest.raises(mod.WrongWord) as wrong:
                parse(table, list(text))
            place, expected = wrong.value.args
            good = text[:place]
            assert good in begins and text[: place + 1] not in begins or good == text
            assert [w for w in expected if w != "$"] == [
                w for w in known if (*good, w) in begins
            ]
            assert ("$" in expected) == (good in right)


def test_the_if_that_an_else_belongs_to():
    table = build(IFS, "do")
    assert conflict(table) == (["if", "x", "if", "x", "do"], "else")
    tree = parse(table, "if x if x y else y".split())
    assert tree == (
        "do",
        "if",
        "x",
        ("do", "if", "x", ("do", "y"), "else", ("do", "y")),
    )


def test_the_shortest_way_to_each_kind_of_conflict():
    plus = {"e": [("e", "+", "e"), ("n",)]}
    assert conflict(build(plus, "e")) == (["e", "+", "e"], "+")
    twice = {"s": [("k", "a"), ("k", "b")], "a": [("n",)], "b": [("n",)]}
    assert conflict(build(twice, "s")) == (["k", "n"], "$")
    assert conflict(build(SUMS, "sum")) is None


def test_a_long_text_and_a_deep_one():
    table = build(SUMS, "sum")
    begin = time.thread_time()
    tree = parse(table, ("n + " * 20_000 + "n").split())
    deep = parse(table, ["("] * 20_000 + ["n"] + [")"] * 20_000)
    assert time.thread_time() - begin < 3
    count = 0
    while tree[0] == "sum" and len(tree) == 4:
        tree, count = tree[1], count + 1
    assert count == 20_000
    depth = 0
    while deep[1] != "n":
        deep = deep[2] if len(deep) == 4 else deep[1]
        depth += deep[0] == "atom"
    assert depth == 20_001
