import random
import time

from _load import load_solution

mod = load_solution(__file__)
waves, cuts = mod.waves, mod.cuts


def graph(text):
    """'a:bc b: c:a' means that a uses b and c, and c uses a."""
    return {word[0]: set(word[2:]) for word in text.split()}


def reached(uses, start):
    found, todo = {start}, [start]
    while todo:
        for b in uses[todo.pop()] - found:
            found.add(b)
            todo.append(b)
    return found


def slow_groups(uses):
    far = {a: reached(uses, a) for a in uses}
    return {tuple(sorted(b for b in uses if b in far[a] and a in far[b])) for a in uses}


def test_without_circles_the_users_come_later():
    assert waves(graph("a:b b:c c: d:")) == [[["c"], ["d"]], [["b"]], [["a"]]]
    assert waves({}) == []


def test_the_longest_way_decides():
    # a uses c directly, and also through b.
    assert waves(graph("a:bc b:c c:")) == [[["c"]], [["b"]], [["a"]]]


def test_a_circle_leaves_together():
    found = waves(graph("a:b b:c c:ad d: e:b"))
    assert found == [[["d"]], [["a", "b", "c"]], [["e"]]]


def test_two_circles_with_a_one_way_street():
    assert waves(graph("a:b b:ac c:d d:c")) == [[["c", "d"]], [["a", "b"]]]


def test_a_module_that_uses_itself():
    assert waves(graph("a:a b:ab")) == [[["a"]], [["b"]]]
    assert cuts(graph("a:a"), ["a"]) == []


def test_every_use_of_a_plain_circle_is_a_cut():
    uses = graph("a:b b:c c:a x:a")
    assert cuts(uses, ["a", "b", "c"]) == [("a", "b"), ("b", "c"), ("c", "a")]


def test_a_second_way_makes_a_cut_useless():
    # Each uses each other one, so a single cut changes nothing.
    assert cuts(graph("a:bc b:ac c:ab"), ["a", "b", "c"]) == []
    # From a to c, there is a way through b. Uses of others do not count.
    uses = graph("a:bcz b:c c:a z:")
    assert cuts(uses, ["a", "b", "c"]) == [("a", "b"), ("b", "c"), ("c", "a")]


def test_random_graphs_against_all_ways():
    rng = random.Random(1)
    large = 0
    for _ in range(200):
        names = "abcdefgh"[: rng.randint(1, 8)]
        chance = rng.uniform(0.05, 0.35)
        uses = {a: {b for b in names if rng.random() < chance} for a in names}
        found = waves(uses)
        groups = [tuple(group) for wave in found for group in wave]
        assert len(groups) == len(set(groups)) and set(groups) == slow_groups(uses)
        assert all(wave == sorted(wave) for wave in found)
        place = {m: i for i, wave in enumerate(found) for group in wave for m in group}
        for i, wave in enumerate(found):
            for group in wave:
                used = {place[b] for a in group for b in uses[a] if b not in group}
                assert i == max(used, default=-1) + 1
                want = []
                for a in group:
                    for b in sorted(uses[a] & set(group) - {a}):
                        without = {m: uses[m] & set(group) for m in group}
                        without[a] = without[a] - {b}
                        if len(slow_groups(without)) > 1:
                            want.append((a, b))
                assert cuts(uses, group) == want
                large += len(group) > 2
    assert large > 40


def test_nothing_is_changed():
    uses = graph("a:b b:c c:ad d:")
    waves(uses)
    cuts(uses, ["a", "b", "c"])
    assert uses == graph("a:b b:c c:ad d:")


def test_a_long_chain_and_a_large_circle():
    n = 5000
    began = time.thread_time()
    chain = {f"m{i}": {f"m{i + 1}"} for i in range(n)} | {f"m{n}": set()}
    assert len(waves(chain)) == n + 1
    chain[f"m{n}"] = {"m0"}
    assert [len(group) for wave in waves(chain) for group in wave] == [n + 1]
    assert time.thread_time() - began < 1
