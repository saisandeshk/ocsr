import copy
import random
from itertools import combinations

from _load import load_solution

mod = load_solution(__file__)
minimal_cover, third_normal_form = mod.minimal_cover, mod.third_normal_form


def reach(columns, rules):
    """The closure, once more."""
    known = set(columns)
    for _ in range(20):
        for left, right in rules:
            if left <= known:
                known |= right
    return known


def rules_of(text):
    parts = (rule.split(">") for rule in text.split())
    return [(set(left), set(right)) for left, right in parts]


def said(rules):
    return sorted("".join(sorted(a)) + ">" + "".join(sorted(b)) for a, b in rules)


def follow(some, rules):
    """Whether each rule of the first list follows from the second one."""
    return all(right <= reach(left, rules) for left, right in some)


def nothing_superfluous(cover):
    for i, (left, right) in enumerate(cover):
        assert len(right) == 1 and not right & left
        assert not follow([(left, right)], cover[:i] + cover[i + 1 :])
        for c in left:
            assert not right <= reach(left - {c}, cover)
    return True


def is_third_normal(table, rules):
    """The definition, for every set of columns in the table and all
    that it determines."""
    subsets = [
        set(s) for n in range(len(table) + 1) for s in combinations(sorted(table), n)
    ]
    whole = [s for s in subsets if reach(s, rules) >= table]
    in_a_key = set().union(*(s for s in whole if not any(t < s for t in whole)))
    return all(s in whole or (reach(s, rules) & table) - s <= in_a_key for s in subsets)


def random_rules(rng, names):
    return [
        (
            set(rng.sample(names, rng.randint(1, 3))),
            set(rng.sample(names, rng.randint(1, 2))),
        )
        for _ in range(rng.randint(1, 6))
    ]


def test_right_sides_are_taken_apart():
    assert said(minimal_cover(rules_of("a>bc"))) == ["a>b", "a>c"]
    assert said(minimal_cover(rules_of("ab>bc"))) == ["ab>c"]


def test_what_says_nothing_or_stands_twice_goes():
    assert minimal_cover(rules_of("ab>a a>a")) == [] and minimal_cover([]) == []
    assert said(minimal_cover(rules_of("a>b a>b a>b"))) == ["a>b"]


def test_a_column_on_the_left_that_is_not_needed():
    assert said(minimal_cover(rules_of("a>b ab>c"))) == ["a>b", "a>c"]
    # Neither of the two alone is enough here.
    assert said(minimal_cover(rules_of("ab>c"))) == ["ab>c"]


def test_a_rule_that_follows_from_a_chain():
    assert said(minimal_cover(rules_of("a>c a>b b>c"))) == ["a>b", "b>c"]


def test_a_shorter_left_side_makes_another_rule_superfluous():
    assert said(minimal_cover(rules_of("ab>c a>b c>b"))) == ["a>c", "c>b"]
    assert said(minimal_cover(rules_of("a>b c>b ab>c"))) == ["a>c", "c>b"]


def test_two_rules_that_each_follow_from_the_other_one():
    # a, b and c determine each other: one of several ways round is kept.
    rules = rules_of("a>bc b>ac c>ab")
    cover = minimal_cover(rules)
    assert follow(rules, cover) and nothing_superfluous(cover) and len(cover) in (3, 4)


def test_a_cover_says_the_same_as_the_list():
    rng = random.Random(0)
    shorter = 0
    for _ in range(300):
        rules = random_rules(rng, list("abcde"))
        cover = minimal_cover(rules)
        assert follow(cover, rules) and follow(rules, cover)
        assert nothing_superfluous(cover)
        shorter += len(cover) < sum(len(right - left) for left, right in rules)
    assert shorter > 100


def test_one_table_for_each_left_side():
    tables = third_normal_form(set("abcde"), rules_of("a>bc c>d a>d b>e"))
    assert sorted(map(sorted, tables)) == [list("abc"), list("be"), list("cd")]


def test_a_table_inside_another_one_is_left_out():
    # A teacher (t) at an hour (h) has one room (r), a course (c) one teacher.
    tables = third_normal_form(set("chrt"), rules_of("c>t hr>c ht>r"))
    assert sorted(map(sorted, tables)) == [list("chr"), list("ct"), list("hrt")]
    tables = third_normal_form(set("abc"), rules_of("ab>c c>a"))
    assert tables == [set("abc")]


def test_a_key_holds_the_pieces_together():
    # Students have a name and courses a room: who takes which course?
    tables = third_normal_form(set("sncr"), rules_of("s>n c>r"))
    assert sorted(map(sorted, tables)) == [list("cr"), list("cs"), list("ns")]


def test_columns_without_a_rule_are_not_lost():
    assert third_normal_form(set("xyz"), []) == [set("xyz")]
    tables = third_normal_form(set("abz"), rules_of("a>b"))
    assert sorted(map(sorted, tables)) == [list("ab"), list("az")]


def test_all_that_third_normal_form_promises():
    rng = random.Random(1)
    several = 0
    for _ in range(150):
        rules, columns = random_rules(rng, list("abcde")), set("abcdef")
        tables = third_normal_form(columns, rules)
        assert set().union(*tables) == columns
        assert all(is_third_normal(t, rules) for t in tables)
        # Every rule can be checked in one table, and one of them has a key.
        inside = [(s & t, reach(s & t, rules) & t) for t in tables for s, _ in rules]
        inside += [
            (set(s), reach(s, rules) & t)
            for t in tables
            for n in range(1, len(t))
            for s in combinations(sorted(t), n)
        ]
        assert follow(rules, inside)
        assert any(reach(t, rules) >= columns for t in tables)
        assert not any(t <= u for t, u in combinations(tables, 2))
        assert not any(u <= t for t, u in combinations(tables, 2))
        several += len(tables) > 2
    assert several > 30


def test_the_rules_that_are_passed_in_stay():
    rules, columns = rules_of("ab>c a>b c>b"), set("abc")
    before = copy.deepcopy((rules, columns))
    minimal_cover(rules)
    third_normal_form(columns, rules)
    assert (rules, columns) == before
