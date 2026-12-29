import copy
import random
import time
from itertools import combinations, product

from _load import load_solution

mod = load_solution(__file__)
closure, keys = mod.closure, mod.keys


def rules_of(text):
    """'ab>c d>e' as a list of rules over columns with one letter."""
    parts = (rule.split(">") for rule in text.split())
    return [(set(left), set(right)) for left, right in parts]


def said(found):
    return ["".join(sorted(key)) for key in found]


def by_tables(names, start, rules):
    """The closure without any chain of rules: a column belongs to it if no table of two
    rows that obeys all rules has rows that agree in start and differ in the column.
    Of two rows, only that matters in which columns they agree."""
    never = set(names)
    for bits in product([False, True], repeat=len(names)):
        agree = {n for n, b in zip(names, bits) if b}
        legal = all(right <= agree for left, right in rules if left <= agree)
        if legal and start <= agree:
            never &= agree
    return never


def random_rules(rng, names):
    return [
        (
            set(rng.sample(names, rng.randint(1, 3))),
            set(rng.sample(names, rng.randint(1, 2))),
        )
        for _ in range(rng.randint(0, 5))
    ]


def test_without_rules_a_set_determines_itself():
    assert closure({"a", "b"}, []) == {"a", "b"} and closure(set(), []) == set()


def test_one_rule_makes_the_next_one_ready():
    rules = rules_of("d>e c>d b>c a>b")
    assert closure({"a"}, rules) == set("abcde")
    assert closure({"c"}, rules) == set("cde")


def test_half_of_a_left_side_is_not_enough():
    rules = rules_of("ab>c c>d")
    assert closure({"a"}, rules) == {"a"}
    assert closure({"a", "b"}, rules) == set("abcd")


def test_an_empty_left_side_belongs_to_everything():
    rules = [(set(), {"x"}), ({"x", "a"}, {"b"})]
    assert closure(set(), rules) == {"x"} and closure({"a"}, rules) == {"a", "b", "x"}
    assert said(keys({"a", "b", "x"}, rules)) == ["a"]


def test_the_closure_agrees_with_all_tables_of_two_rows():
    rng = random.Random(0)
    grown = 0
    for _ in range(200):
        rules = random_rules(rng, list("abcdef"))
        start = set(rng.sample("abcdef", rng.randint(0, 3)))
        got = closure(start, rules)
        assert got == by_tables("abcdef", start, rules)
        grown += got > start
    assert grown > 20


def test_a_table_without_rules_has_one_key():
    assert keys({"a", "b", "c"}, []) == [{"a", "b", "c"}]


def test_every_key_is_found_and_no_larger_set():
    assert said(keys(set("abc"), rules_of("a>bc"))) == ["a"]
    assert said(keys(set("abc"), rules_of("ab>c c>a"))) == ["ab", "bc"]
    # The keys may have different sizes.
    assert said(keys(set("abcd"), rules_of("a>bcd bc>a"))) == ["a", "bc"]
    assert said(keys(set("abcd"), rules_of("ad>bc bc>ad"))) == ["ad", "bc"]


def test_a_column_that_brings_itself_is_still_needed():
    assert said(keys(set("abc"), rules_of("ab>bc"))) == ["ab"]


def test_two_columns_for_the_same_thing_double_the_keys():
    rules = rules_of("a>b b>a c>d d>c e>f f>e")
    got = said(keys(set("abcdef"), rules))
    assert got == ["".join(p) for p in product("ab", "cd", "ef")]


def test_keys_agree_with_a_look_at_all_subsets():
    rng = random.Random(1)
    several = 0
    for _ in range(150):
        rules = random_rules(rng, list("abcde"))
        sets = [set(s) for n in range(6) for s in combinations("abcde", n)]
        good = [s for s in sets if by_tables("abcde", s, rules) == set("abcde")]
        want = [s for s in good if not any(t < s for t in good)]
        assert keys(set("abcde"), rules) == want
        several += len(want) > 1
    assert several > 20


def test_a_wide_table_does_not_take_long():
    names = [f"c{i:02}" for i in range(24)]
    rules = [({names[i], names[i + 1]}, {names[i + 14]}) for i in range(10)]
    start = time.thread_time()
    assert keys(set(names), rules) == [set(names[:14])]
    rules.append(({names[23]}, {names[14]}))
    assert keys(set(names), rules) == [set(names[:14])]
    assert time.thread_time() - start < 3


def test_what_is_passed_in_stays_the_same():
    columns, rules, start = set("abcd"), rules_of("a>b b>c"), {"a"}
    before = copy.deepcopy((columns, rules, start))
    closure(start, rules)
    keys(columns, rules)
    assert (columns, rules, start) == before
