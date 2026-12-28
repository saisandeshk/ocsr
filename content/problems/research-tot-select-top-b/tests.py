import re
from fractions import Fraction

from solution import next_states, tree_search


def start(*numbers):
    return tuple((Fraction(n), str(n)) for n in numbers)


def value(text):
    return eval(re.sub(r"\d+", r"Fraction(\g<0>)", text), {"Fraction": Fraction})


def uses(text):
    return sorted(int(n) for n in re.findall(r"\d+", text))


def flat(values):
    return 0


def test_two_numbers_have_six_results_in_order():
    ends = next_states(start(6, 2))
    assert [v for ((v, _),) in ends] == [8, 4, -4, 12, 3, Fraction(1, 3)]
    assert [t for ((_, t),) in ends] == [
        "(6 + 2)",
        "(6 - 2)",
        "(2 - 6)",
        "(6 * 2)",
        "(6 / 2)",
        "(2 / 6)",
    ]


def test_the_result_goes_to_the_end_and_the_others_stay():
    states = next_states(start(1, 2, 3, 4))
    assert len(states) == 36
    assert states[0] == (*start(3, 4), (Fraction(3), "(1 + 2)"))
    # The pair of positions 0 and 2 comes next
    assert states[6] == (*start(2, 4), (Fraction(4), "(1 + 3)"))


def test_nothing_is_divided_by_zero():
    ends = next_states(((Fraction(0), "(2 - 2)"), (Fraction(5), "5")))
    assert [v for ((v, _),) in ends] == [5, -5, 5, 0, 0]


def test_the_texts_say_how_the_values_came_about():
    for state in next_states(next_states(start(2, 3, 7))[5]):
        assert all(value(text) == v for v, text in state)


def test_a_wide_search_finds_every_game_that_can_be_won():
    for game in ((4, 9, 10, 13), (3, 3, 8, 8), (1, 5, 5, 5), (6, 6, 6, 6)):
        text = tree_search(game, flat, 10_000)
        assert value(text) == 24
        assert uses(text) == sorted(game)


def test_a_game_that_cannot_be_won_gives_none():
    assert tree_search((1, 1, 1, 1), flat, 10_000) is None
    assert tree_search((5, 7), flat, 1) is None


def test_two_and_three_numbers_can_be_a_game_too():
    assert tree_search((8, 3), flat, 1) == "(8 * 3)"
    assert value(tree_search((2, 3, 4), flat, 100)) == 24


def test_a_perfect_judge_needs_no_width():
    def knows(values):
        return any(
            Fraction(24) in [v for ((v, _),) in ends(state)] for state in down(values)
        )

    def down(values):
        states = [tuple((v, "") for v in values)]
        while len(states[0]) > 2:
            states = [new for state in states for new in next_states(state)]
        return states

    def ends(state):
        return next_states(state)

    assert value(tree_search((4, 9, 10, 13), knows, 1)) == 24
    assert value(tree_search((3, 3, 8, 8), knows, 1)) == 24


def test_the_judge_decides_and_equals_keep_their_order():
    # Every state looks the same: the first one, 1 + 2, is kept, and 3 and 21 make 24
    assert tree_search((1, 2, 21), flat, 1) == "(21 + (1 + 2))"
    # A judge that likes small sums takes 1 - 21 first
    assert tree_search((1, 2, 21), lambda values: -sum(values), 1) is None


def test_the_judge_is_asked_once_for_each_state_and_never_at_the_end():
    asked = []
    tree_search((1, 2, 3, 4), lambda values: asked.append(values) or 0, 5)
    assert sorted({len(values) for values in asked}) == [2, 3]
    assert len(asked) <= 36 + 5 * 18
