import copy
import random
from itertools import combinations, product

from _load import load_solution

mod = load_solution(__file__)
is_lossless, split = mod.is_lossless, mod.split


def rules_of(text):
    parts = (rule.split(">") for rule in text.split())
    return [(set(left), set(right)) for left, right in parts]


def sets(text):
    return [set(part) for part in text.split()]


def reach(columns, rules):
    known = set(columns)
    for _ in range(20):
        for left, right in rules:
            if left <= known:
                known |= right
    return known


# In a table of three rows it matters only which of them agree in a column.
PATTERNS = [(0, 0, 0), (0, 0, 1), (0, 1, 0), (0, 1, 1), (0, 1, 2)]


def by_all_tables(names, parts, rules):
    """Whether no table of three rows that obeys the rules gets a new row from the join.
    That is enough for up to three parts."""
    for columns in product(PATTERNS, repeat=len(names)):
        rows = [dict(zip(names, values)) for values in zip(*columns)]
        legal = all(
            any(a[c] != b[c] for c in left) or all(a[c] == b[c] for c in right)
            for left, right in rules
            for a, b in combinations(rows, 2)
        )
        if not legal:
            continue
        joined = [{}]
        for part in parts:
            pieces = [{c: r[c] for c in part} for r in rows]
            joined = [
                {**x, **p}
                for x in joined
                for p in pieces
                if all(x.get(c, v) == v for c, v in p.items())
            ]
        if any(row not in rows for row in joined):
            return False
    return True


def random_rules(rng, names, most=4):
    return [
        (set(rng.sample(names, rng.randint(1, 2))), {rng.choice(names)})
        for _ in range(rng.randint(0, most))
    ]


def is_bcnf(part, rules):
    for n in range(1, len(part)):
        for s in map(set, combinations(sorted(part), n)):
            inside = reach(s, rules) & part
            if inside != s and inside != part:
                return False
    return True


def test_the_shared_columns_are_a_key_of_one_part():
    assert is_lossless(set("abc"), sets("ab ac"), rules_of("a>b")) is True
    assert is_lossless(set("abc"), sets("ab ac"), rules_of("a>c")) is True
    assert is_lossless(set("abc"), sets("ab ac"), rules_of("b>a")) is False


def test_without_a_shared_column_all_is_mixed():
    assert not is_lossless(set("ab"), sets("a b"), [])
    assert is_lossless(set("ab"), sets("a ab"), []) and is_lossless({"a"}, [{"a"}], [])


def test_a_chain_of_rules_can_save_a_cut():
    rules = rules_of("d>e c>d b>c")
    assert is_lossless(set("abcde"), sets("ab bcde"), rules)
    assert not is_lossless(set("abcde"), sets("abc de"), rules)


def test_three_parts_that_only_work_together():
    parts = sets("ab bc cd")
    assert is_lossless(set("abcd"), parts, rules_of("b>c c>d"))
    assert not is_lossless(set("abcd"), parts, rules_of("b>c"))
    assert not is_lossless(set("abc"), sets("ab bc ca"), [])


def test_numbers_change_in_the_whole_column():
    # Two unknown values become the same one first, and both become known later.
    parts = sets("ad ab be cde ae")
    rules = rules_of("a>c b>c c>d de>c ce>a")
    assert is_lossless(set("abcde"), parts, rules)
    assert not is_lossless(set("abcde"), parts, rules[:4])


def test_the_chase_agrees_with_all_small_tables():
    rng = random.Random(0)
    good = 0
    for _ in range(100):
        rules = random_rules(rng, list("abcd"), 6)
        parts = [
            set(rng.sample("abcd", rng.randint(2, 3)))
            for _ in range(rng.choice([2, 3]))
        ]
        if set().union(*parts) != set("abcd"):
            continue
        want = by_all_tables("abcd", parts, rules)
        assert is_lossless(set("abcd"), parts, rules) == want, (parts, rules)
        good += want
    assert 10 < good < 60


def test_a_table_in_normal_form_is_not_cut():
    assert split(set("abc"), rules_of("a>bc")) == [set("abc")]
    assert split(set("abc"), []) == [set("abc")]
    assert split(set("abc"), rules_of("a>bc bc>a")) == [set("abc")]


def test_a_column_that_hangs_on_another_one_moves_out():
    parts = split(set("abc"), rules_of("a>b b>c"))
    assert sorted(map(sorted, parts)) == [list("ab"), list("bc")]


def test_a_rule_that_only_follows_counts_inside_a_part():
    # b determines d, though no rule says so within the part that has lost c.
    parts = split(set("abcde"), rules_of("a>b b>c c>d"))
    assert all(is_bcnf(p, rules_of("a>b b>c c>d")) for p in parts)
    assert is_lossless(set("abcde"), parts, rules_of("a>b b>c c>d"))


def test_every_split_is_lossless_and_in_normal_form():
    rng = random.Random(1)
    cut = 0
    for _ in range(120):
        rules, columns = random_rules(rng, list("abcdef"), 5), set("abcdef")
        parts = split(columns, rules)
        assert set().union(*parts) == columns
        assert all(is_bcnf(p, rules) for p in parts), (parts, rules)
        assert is_lossless(columns, parts, rules)
        cut += len(parts) > 2
    assert cut > 30


def test_nothing_that_is_passed_in_changes():
    columns, parts, rules = set("abc"), sets("ab bc"), rules_of("a>b b>c")
    before = copy.deepcopy((columns, parts, rules))
    is_lossless(columns, parts, rules)
    split(columns, rules)
    assert (columns, parts, rules) == before
