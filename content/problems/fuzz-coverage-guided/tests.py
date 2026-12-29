import random

from _load import load_solution

mod = load_solution(__file__)
observe, fuzz, mutate = mod.observe, mod.fuzz, mod.mutate


def quiet(data, reach):
    """Always reaches the same point."""
    reach(0)


def ladder(data, reach):
    """Three bytes, asked for one after the other, and then it breaks."""
    for i, want in enumerate(b"abc"):
        if data[i : i + 1] != bytes([want]):
            return
        reach(i)
    raise RuntimeError("found")


def test_the_points_are_collected():
    def target(data, reach):
        for b in data:
            reach(b)

    assert observe(target, bytes([3, 1, 3])) == (frozenset({1, 3}), False)
    assert observe(target, b"") == (frozenset(), False)


def test_a_crash_keeps_the_points_before_it():
    def target(data, reach):
        reach(1)
        reach(data[5])
        reach(2)

    assert observe(target, b"abc") == (frozenset({1}), True)
    assert observe(target, b"abcdef") == (frozenset({1, 2, ord("f")}), False)


def test_every_exception_is_a_crash():
    for error in (ValueError, IndexError, ZeroDivisionError, AssertionError):

        def target(data, reach):
            raise error

        assert observe(target, b"") == (frozenset(), True)


def test_nothing_new_leaves_only_the_seeds():
    seeds = [b"one", b"two"]
    found = fuzz(quiet, seeds, 200, random.Random(0))
    assert found.crash is None and found.runs == 200 and found.corpus == seeds
    assert seeds == [b"one", b"two"]


def test_the_budget_counts_every_run():
    for budget in (1, 2, 3, 50):
        ran = []
        found = fuzz(lambda d, r: ran.append(d), [b"a", b"b"], budget, random.Random(0))
        assert len(ran) == found.runs == budget
        assert ran[:2] == [b"a", b"b"][:budget] and found.crash is None
        assert found.corpus == [b"a", b"b"][:budget]


def test_a_seed_that_crashes_ends_it():
    found = fuzz(ladder, [b"x", b"abc", b"y"], 100, random.Random(0))
    assert tuple(found) == (b"abc", 2, [b"x"])


def test_an_input_is_kept_only_if_it_is_new():
    # The length is the point: new is each length that did not occur before.
    found = fuzz(lambda d, reach: reach(len(d)), [b"abc"], 400, random.Random(1))
    lengths = [len(d) for d in found.corpus]
    assert len(set(lengths)) == len(lengths) > 4 and found.corpus[0] == b"abc"


def test_the_points_of_all_runs_count_as_seen():
    # Every input has the point of its length, and two seeds share theirs.
    ran = []
    target = lambda d, reach: (ran.append(d), reach(len(d) // 2))
    found = fuzz(target, [b"ab", b"cd"], 300, random.Random(2))
    seen, want = {1}, [b"ab", b"cd"]
    for d in ran[2:]:
        if len(d) // 2 not in seen:
            seen.add(len(d) // 2)
            want.append(d)
    assert found.corpus == want


def test_each_input_comes_from_the_corpus_by_the_agreed_draws():
    ran = []
    found = fuzz(
        lambda d, reach: (ran.append(d), reach(sum(d) % 7)),
        [b"seed"],
        500,
        random.Random(3),
    )
    rng, corpus, seen = random.Random(3), [b"seed"], {sum(b"seed") % 7}
    for d in ran[1:]:
        assert d == mutate(rng.choice(corpus), rng)
        if sum(d) % 7 not in seen:
            seen.add(sum(d) % 7)
            corpus.append(d)
    assert found.corpus == corpus


def test_the_ladder_is_climbed():
    for seed in range(3):
        found = fuzz(ladder, [b"..."], 60_000, random.Random(seed))
        assert found.crash is not None and found.crash.startswith(b"abc")
        assert found.runs < 60_000 and b"a" == found.corpus[1][:1]
        assert all(not d.startswith(b"abc") for d in found.corpus)


def test_the_mistake_in_the_picture_reader_is_found():
    found = fuzz(mod.read_picture, [b"hello!"], 200_000, random.Random(4))
    assert found.crash is not None and found.crash[:4] == b"PIC!"
    width, height, pixels = found.crash[4], found.crash[5], found.crash[6:]
    assert width * height > 255 and len(pixels) < width * height
    assert observe(mod.read_picture, found.crash)[1] is True
