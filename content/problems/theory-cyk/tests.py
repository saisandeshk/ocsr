import itertools
import math
import random
from collections import Counter

from _load import load_solution

count_trees = load_solution(__file__).count_trees

# As many a as b, all a first.
EQUAL = [("S", "A", "B"), ("S", "A", "T"), ("T", "S", "B"), ("A", "a"), ("B", "b")]
SENTENCE = [
    ("S", "NP", "VP"),
    ("VP", "V", "NP"),
    ("VP", "VP", "PP"),
    ("PP", "P", "NP"),
    ("NP", "NP", "PP"),
    ("NP", "she"),
    ("NP", "stars"),
    ("NP", "glasses"),
    ("V", "sees"),
    ("P", "with"),
]


def catalan(n):
    return math.comb(2 * n, n) // (n + 1)


def by_rewriting(rules, start, words):
    """Always replace the first symbol, in every way:
    one such derivation for each tree."""
    n = len(words)
    forms = Counter({(0, (start,)): 1})  # (words made already, symbols left)
    for _ in range(2 * n - 1):
        after = Counter()
        for (done, rest), count in forms.items():
            for rule in rules:
                if not rest or rule[0] != rest[0]:
                    continue
                if len(rule) == 3 and done + len(rest) < n:
                    after[done, rule[1:] + rest[1:]] += count
                elif len(rule) == 2 and done < n and rule[1] == words[done]:
                    after[done + 1, rest[1:]] += count
        forms = after
    return forms[n, ()]


def test_a_single_word_needs_a_rule():
    assert count_trees([("S", "yes")], "S", ["yes"]) == 1
    assert count_trees([("S", "yes")], "S", ["no"]) == 0


def test_an_empty_sentence_has_no_tree():
    assert count_trees(EQUAL, "S", []) == 0


def test_as_many_of_one_as_of_the_other():
    for n in range(1, 9):
        for w in map("".join, itertools.product("ab", repeat=n)):
            right = n % 2 == 0 and w == "a" * (n // 2) + "b" * (n // 2)
            assert count_trees(EQUAL, "S", list(w)) == right


def test_the_symbol_at_the_top_counts():
    assert count_trees(EQUAL, "T", list("abb")) == 1
    assert count_trees(EQUAL, "S", list("abb")) == 0


def test_a_sentence_with_two_meanings():
    words = "she sees stars with glasses".split()
    assert count_trees(SENTENCE, "S", words) == 2
    assert count_trees(SENTENCE, "S", words[:3]) == 1
    assert count_trees(SENTENCE, "S", words[:4]) == 0


def test_all_ways_to_put_brackets():
    # S → S S | x: the trees over n leaves are the Catalan numbers.
    rules = [("S", "S", "S"), ("S", "x")]
    got = [count_trees(rules, "S", ["x"] * n) for n in range(1, 12)]
    assert got == [catalan(n - 1) for n in range(1, 12)]


def test_small_random_grammars_agree_with_rewriting():
    rng = random.Random(1)
    some = 0
    for _ in range(60):
        every = [(a, b, c) for a in "SXY" for b in "SXY" for c in "SXY"]
        rules = rng.sample(every, 6) + [("S", "p"), ("X", "q"), ("Y", "p"), ("Y", "q")]
        words = [rng.choice("pq") for _ in range(rng.randint(2, 6))]
        want = by_rewriting(rules, "S", words)
        some += want > 1
        assert count_trees(rules, "S", words) == want
    assert some > 10


def test_sixty_words_with_more_trees_than_a_float_can_hold_exactly():
    rules = [("S", "S", "S"), ("S", "x")]
    got = count_trees(rules, "S", ["x"] * 60)
    assert got == catalan(59) and isinstance(got, int)


def test_rules_and_words_stay_as_they_were():
    rules, words = list(EQUAL), list("aabb")
    count_trees(rules, "S", words)
    assert rules == EQUAL and words == list("aabb")
