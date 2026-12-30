import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
crossings, hidden_ties, best_move = mod.crossings, mod.hidden_ties, mod.best_move

OWNER = {"a": "red", "b": "red", "c": "blue", "d": "blue", "e": "green"}


def commits(text):
    return [set(word) for word in text.split()]


def test_a_crossing_needs_two_teams():
    assert crossings(commits("a ab cd ac abcde e"), OWNER) == 2
    assert crossings([], OWNER) == 0


def test_the_share_counts_each_commit_once():
    # a and c: two common ones, five with at least one of them.
    ties = hidden_ties(commits("ac ac a a c"), OWNER, 1, 9)
    assert ties == [("a", "c", pytest.approx(0.4))]


def test_only_pairs_across_a_border_count():
    ties = hidden_ties(commits("ab ab ab cd ad"), OWNER, 1, 9)
    assert [tie[:2] for tie in ties] == [("a", "d")]


def test_rare_pairs_and_large_commits_are_left_out():
    history = commits("ac ac be abcde abcde a")
    assert hidden_ties(history, OWNER, 2, 4) == [("a", "c", pytest.approx(2 / 3))]
    assert len(hidden_ties(history, OWNER, 2, 5)) == 8
    assert hidden_ties(history, OWNER, 5, 5) == []


def test_the_strongest_tie_comes_first():
    ties = hidden_ties(commits("bd bd ae ae a ce ce"), OWNER, 1, 9)
    assert [tie[:2] for tie in ties] == [("b", "d"), ("c", "e"), ("a", "e")]
    equal = hidden_ties(commits("bc ad"), OWNER, 1, 9)
    assert equal == [("a", "d", 1), ("b", "c", 1)]


def test_a_move_saves_and_costs():
    history = commits("ac ac acd ab")
    # a to blue saves three crossings and makes a new one with b.
    assert best_move(history, OWNER) == ("a", "blue", 2)
    assert best_move(commits("ac ab"), OWNER) == ("c", "red", 1)
    assert best_move(commits("ac ab cd"), OWNER) is None
    assert best_move(commits("a b cd"), OWNER) is None


def test_three_teams_in_one_commit_cannot_be_saved():
    assert best_move(commits("ace ace"), OWNER) is None


def test_equal_moves_in_alphabetical_order():
    assert best_move(commits("ae ce"), OWNER) == ("a", "green", 1)
    assert best_move(commits("ae ac"), OWNER) == ("a", "blue", 1)


def test_random_histories_against_every_move():
    rng = random.Random(1)
    found = 0
    for _ in range(150):
        owner = {f: rng.choice(["x", "y", "z"]) for f in "abcdef"}
        history = [set(rng.sample("abcdef", rng.randint(1, 4))) for _ in range(12)]
        now = crossings(history, owner)
        moves = [
            (crossings(history, owner | {f: t}) - now, f, t)
            for f in owner
            for t in set(owner.values())
        ]
        change, f, t = min(moves)
        assert best_move(history, owner) == ((f, t, -change) if change < 0 else None)
        found += change < 0
    assert found > 50


def test_a_long_history():
    rng = random.Random(2)
    files = [f"f{i}" for i in range(2000)]
    owner = {f: f"t{rng.randrange(20)}" for f in files}
    history = [set(rng.sample(files, rng.randint(1, 6))) for _ in range(20_000)]
    began = time.thread_time()
    assert best_move(history, owner)[2] > 0
    assert time.thread_time() - began < 1
