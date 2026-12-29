import copy
import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
accepts, determinize = mod.accepts, mod.determinize


def from_end(n):
    moves = {(0, "0"): {0}, (0, "1"): {0, 1}}
    for i in range(1, n):
        moves[i, "0"] = moves[i, "1"] = {i + 1}
    return moves, 0, {n}


def words(letters, longest):
    for n in range(longest + 1):
        yield from map("".join, itertools.product(letters, repeat=n))


def some_way(moves, q, final, word):
    """The definition: try every way."""
    if not word:
        return q in final
    return any(some_way(moves, r, final, word[1:]) for r in moves.get((q, word[0]), ()))


def test_the_empty_word_stays_at_the_start():
    assert accepts({}, 0, {0}, "") is True
    assert accepts({(0, "a"): {1}}, 0, {1}, "") is False


def test_a_missing_move_ends_the_way():
    # Accepts "ab" and nothing else.
    moves = {(0, "a"): {1}, (1, "b"): {2}}
    assert [w for w in words("ab", 4) if accepts(moves, 0, {2}, w)] == ["ab"]


def test_the_third_letter_from_the_end():
    moves, start, final = from_end(3)
    for w in words("01", 7):
        assert accepts(moves, start, final, w) == (len(w) >= 3 and w[-3] == "1")


def test_a_long_word_with_two_ways_at_each_letter():
    moves = {(0, "a"): {0, 1}, (1, "a"): {0, 1}, (1, "b"): {2}}
    assert accepts(moves, 0, {2}, "a" * 5000 + "b")
    assert not accepts(moves, 0, {2}, "a" * 5000 + "bb")


def test_the_table_of_a_small_automaton():
    # Words over a and b that end in "ab".
    moves = {(0, "a"): {0, 1}, (0, "b"): {0}, (1, "b"): {2}}
    f = lambda *q: frozenset(q)
    assert determinize(moves, 0, "ab") == {
        f(0): {"a": f(0, 1), "b": f(0)},
        f(0, 1): {"a": f(0, 1), "b": f(0, 2)},
        f(0, 2): {"a": f(0, 1), "b": f(0)},
    }


def test_the_empty_set_has_a_row_of_its_own():
    table = determinize({(0, "a"): {1}}, 0, "ab")
    none = frozenset()
    assert table[none] == {"a": none, "b": none} and len(table) == 3


def test_what_no_word_leads_to_is_left_out():
    # Nothing leads to state 5, and no word to 1 and 2 at the same time.
    moves = {(0, "a"): {1}, (1, "a"): {2}, (2, "a"): {0}, (5, "a"): {0, 1}}
    assert set(determinize(moves, 0, "a")) == {frozenset({q}) for q in (0, 1, 2)}


def test_the_table_doubles_with_each_place():
    for n in range(1, 9):
        assert len(determinize(*from_end(n)[:2], "01")) == 2**n


def test_both_automata_accept_the_same_words():
    rng = random.Random(0)
    for _ in range(30):
        moves = {
            (q, a): {r for r in range(4) if rng.random() < 0.35}
            for q in range(4)
            for a in "xyz"
            if rng.random() < 0.8
        }
        start, final = rng.randrange(4), {rng.randrange(4)}
        table = determinize(moves, start, "xyz")
        for w in words("xyz", 4):
            now = frozenset({start})
            for a in w:
                now = table[now][a]
            truth = some_way(moves, start, final, w)
            assert bool(now & final) == truth
            assert accepts(moves, start, final, w) == truth


def test_the_moves_stay_as_they_were():
    moves, start, final = from_end(3)
    before = copy.deepcopy(moves)
    accepts(moves, start, final, "10110")
    determinize(moves, start, "01")
    assert moves == before
