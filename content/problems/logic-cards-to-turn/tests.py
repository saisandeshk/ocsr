from itertools import product

from _load import load_solution

mod = load_solution(__file__)
implies, state, must_turn = mod.implies, mod.state, mod.must_turn

LETTERS, NUMBERS = list("ABCDEFGHIK"), list(range(10))
CARDS = [("front", "E"), ("front", "K"), ("back", 4), ("back", 7)]


def vowel(letter):
    return letter in "AEIOU"


def even(number):
    return number % 2 == 0


def by_all_tables(rule, cards, fronts, backs):
    """A card has to be turned if two tables differ only in its hidden side, and the
    claim is true for one of them and false for the other."""
    hidden = [backs if side == "front" else fronts for side, _ in cards]

    def holds(table):
        return all(rule(seen, h) if side == "front" else rule(h, seen)
                   for (side, seen), h in zip(cards, table))

    needed = set()
    for table in product(*hidden):
        for i, others in enumerate(hidden):
            for h in others:
                if holds(table) != holds((*table[:i], h, *table[i + 1:])):
                    needed.add(i)
    return sorted(needed)


def test_only_one_of_four_cases_breaks_a_promise():
    cases = [implies(p, q) for p, q in product((True, False), repeat=2)]
    assert cases == [True, False, True, True] and all(type(c) is bool for c in cases)


def test_the_vowel_and_the_odd_number_are_turned():
    rule = lambda a, b: implies(vowel(a), even(b))
    states = [state(rule, card, LETTERS, NUMBERS) for card in CARDS]
    assert states == ["open", "kept", "kept", "open"]
    assert must_turn(rule, CARDS, LETTERS, NUMBERS) == [0, 3]


def test_the_contrapositive_asks_for_the_same_cards():
    rule = lambda a, b: implies(not even(b), not vowel(a))
    assert must_turn(rule, CARDS, LETTERS, NUMBERS) == [0, 3]


def test_the_converse_asks_for_the_other_two():
    rule = lambda a, b: implies(even(b), vowel(a))
    assert must_turn(rule, CARDS, LETTERS, NUMBERS) == [1, 2]


def test_if_and_only_if_needs_every_card():
    rule = lambda a, b: vowel(a) == even(b)
    assert must_turn(rule, CARDS, LETTERS, NUMBERS) == [0, 1, 2, 3]


def test_a_rule_that_is_broken_already_needs_no_look():
    rule = lambda a, b: vowel(a) and even(b)
    states = [state(rule, card, LETTERS, NUMBERS) for card in CARDS]
    assert states == ["open", "broken", "open", "broken"]
    assert must_turn(rule, CARDS, LETTERS, NUMBERS) == []
    assert must_turn(rule, [CARDS[0], CARDS[2]], LETTERS, NUMBERS) == [0, 1]


def test_what_may_be_hidden_decides():
    rule = lambda a, b: implies(vowel(a), even(b))
    # If all numbers are even, or no letter is a vowel, nothing can go wrong.
    assert must_turn(rule, [("front", "E")], LETTERS, [2, 4, 8]) == []
    assert must_turn(rule, [("back", 7)], list("BCD"), NUMBERS) == []
    assert state(rule, ("front", "E"), LETTERS, [3, 5]) == "broken"


def test_every_small_rule_agrees_with_all_tables():
    fronts, backs = ["a", "b"], [0, 1, 2]
    cards = [("front", "a"), ("back", 1), ("front", "b")]
    for bits in product((True, False), repeat=6):
        kept = dict(zip(product(fronts, backs), bits))
        rule = lambda f, b: kept[f, b]
        assert must_turn(rule, cards, fronts, backs) == by_all_tables(
            rule, cards, fronts, backs)
