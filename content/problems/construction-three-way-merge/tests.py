import copy
import random

from _load import load_solution

mod = load_solution(__file__)
merge, revert = mod.merge, mod.revert


def lines(text):
    return text.split()


def change(rng, base, where, word):
    """The base with some lines replaced, removed or doubled, only at some places."""
    result = []
    for i, line in enumerate(base):
        kind = rng.choice(["keep", "new", "gone", "more"]) if i in where else "keep"
        result += {
            "keep": [line],
            "new": [f"{word}{i}"],
            "gone": [],
            "more": [line, f"{word}{i}"],
        }[kind]
    return result


def test_changes_at_different_places_are_both_kept():
    base = lines("a b c d e")
    assert merge(base, lines("a B c d e"), lines("a b c D e")) == lines("a B c D e")


def test_new_lines_and_lost_lines_shift_the_rest():
    base = lines("a b c d e f")
    ours, theirs = lines("x y a b c d e f"), lines("a c d e F")
    assert merge(base, ours, theirs) == lines("x y a c d e F")


def test_what_only_one_has_changed_is_taken_from_there():
    base, new = lines("a b c"), lines("a x y c z")
    assert merge(base, new, base) == new and merge(base, base, new) == new
    assert merge(base, base, base) == base


def test_the_same_change_on_both_sides_is_no_conflict():
    base, new = lines("a b c"), lines("a x c d")
    assert merge(base, new, new) == new
    assert merge(base, lines("a x c"), lines("a x c d")) == lines("a x c d")


def test_two_versions_of_a_line_are_a_conflict():
    got = merge(lines("a b c"), lines("a x c"), lines("a y z c"))
    assert got == ["a", (["x"], ["y", "z"]), "c"]


def test_a_line_that_one_removes_and_the_other_changes():
    assert merge(lines("a b c"), lines("a c"), lines("a y c")) == [
        "a",
        ([], ["y"]),
        "c",
    ]


def test_a_change_at_the_end_is_not_forgotten():
    assert merge(lines("a b"), lines("a b x"), lines("a b y")) == [
        "a",
        "b",
        (["x"], ["y"]),
    ]
    assert merge(lines("a b"), lines("a b x"), lines("z a b")) == lines("z a b x")
    assert merge([], ["x"], []) == ["x"] and merge([], ["x"], ["y"]) == [(["x"], ["y"])]
    assert merge([], [], []) == []


def test_neighbors_without_a_common_line_between_them_conflict():
    got = merge(lines("a b c d"), lines("a B c d"), lines("a b C d"))
    assert got == ["a", (["B", "c"], ["b", "C"]), "d"]


def test_several_conflicts_and_changes_in_one_text():
    base = lines("a b c d e f g h")
    ours = lines("a 1 c D e f 3 h")
    theirs = lines("a 2 c d e F g h")
    want = ["a", (["1"], ["2"]), "c", "D", "e", (["f", "3"], ["F", "g"]), "h"]
    assert merge(base, ours, theirs) == want


def test_with_sides_exchanged_only_the_conflicts_turn_around():
    rng = random.Random(0)
    conflicts = 0
    for _ in range(200):
        base = [f"line {i}" for i in range(8)]
        ours = change(rng, base, set(rng.sample(range(8), 3)), "o")
        theirs = change(rng, base, set(rng.sample(range(8), 3)), "t")
        got = merge(base, ours, theirs)
        turned = [x if isinstance(x, str) else x[::-1] for x in got]
        assert merge(base, theirs, ours) == turned
        # Taking one side of each conflict loses no line of that side's own changes.
        flat = [y for x in got for y in ([x] if isinstance(x, str) else x[0])]
        assert [x for x in flat if x[0] == "o"] == [x for x in ours if x[0] == "o"]
        conflicts += any(not isinstance(x, str) for x in got)
    assert 50 < conflicts < 200


def test_changes_that_are_far_apart_never_conflict():
    rng = random.Random(1)
    for _ in range(200):
        base = [f"line {i}" for i in range(12)]
        where = [i for i in range(12) if i % 3 == 0]
        rng.shuffle(where)
        seed = rng.random()
        ours = change(random.Random(seed), base, set(where[:2]), "new")
        theirs = change(random.Random(seed + 1), base, set(where[2:]), "new")
        got = merge(base, ours, theirs)
        assert all(isinstance(x, str) for x in got)
        # The two changes, made one after the other, by hand.
        one = {line: [] for line in ["", *base]}
        for side in (ours, theirs):
            last = ""
            for x in side:
                if x in one:
                    last = x
                elif x not in one[last]:
                    one[last].append(x)
        gone = {x for x in base if x not in ours or x not in theirs}
        want = [y for x in one for y in ([x] if x and x not in gone else []) + one[x]]
        assert sorted(got) == sorted(want)


def test_an_old_change_is_taken_out_of_the_text_of_today():
    before, after = lines("a b c d e"), lines("a b X c d e")
    now = lines("0 a b X c D e")
    assert revert(now, before, after) == lines("0 a b c D e")
    assert revert(after, before, after) == before


def test_a_change_that_was_built_upon_cannot_be_taken_out_alone():
    before, after = lines("a b c"), lines("a x c")
    assert revert(lines("a x2 c"), before, after) == ["a", (["x2"], ["b"]), "c"]
    # If it is gone already, there is nothing to do.
    assert revert(before, before, after) == before


def test_the_texts_are_not_changed():
    base, ours, theirs = lines("a b c"), lines("a x c q"), lines("a y c")
    before = copy.deepcopy((base, ours, theirs))
    got = merge(base, ours, theirs)
    got.append("more")
    assert merge(base, ours, base) == ours
    assert (base, ours, theirs) == before
