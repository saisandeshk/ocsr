import random
import time

from _load import load_solution

mod = load_solution(__file__)
Letter, Copy, order = mod.Letter, mod.Copy, mod.order


def test_the_order_of_a_small_tree():
    letters = {
        ("a", 0): Letter("d", None, "right"),
        ("a", 1): Letter("g", ("a", 0), "right"),
        ("a", 2): Letter("c", ("a", 0), "left"),
        ("b", 0): Letter("h", None, "right"),
        ("b", 1): Letter("a", ("a", 2), "left"),
        ("b", 2): Letter("b", ("b", 1), "right"),
        ("b", 3): Letter("e", ("a", 1), "left"),
        ("c", 0): Letter("f", ("a", 1), "left"),
    }
    names = order(letters)
    assert "".join(letters[x].char for x in names) == "abcdefgh"
    backward = dict(reversed(letters.items()))
    assert order(backward) == names
    assert order({}) == []


def test_numbers_are_compared_as_numbers():
    letters = {("a", i): Letter(str(i % 10), None, "right") for i in range(12)}
    assert order(letters) == [("a", i) for i in range(12)]


def test_the_place_of_a_new_letter_by_hand():
    copy = Copy("a")
    assert copy.text() == ""
    letters, gone = copy.insert(0, "ac")
    first, second = ("a", 0), ("a", 1)
    right = {first: Letter("a", None, "right"), second: Letter("c", first, "right")}
    assert letters == right and gone == set()
    assert copy.insert(1, "b")[0] == {("a", 2): Letter("b", second, "left")}
    assert copy.insert(3, "d")[0] == {("a", 3): Letter("d", second, "right")}
    assert copy.insert(0, "_")[0] == {("a", 4): Letter("_", first, "left")}
    assert copy.text() == "_abcd"


def test_removed_letters_still_hold_their_place():
    copy = Copy("a")
    copy.insert(0, "abc")
    assert copy.delete(1, 1) == ({}, {("a", 1)})
    assert copy.text() == "ac"
    assert copy.insert(1, "X")[0] == {("a", 3): Letter("X", ("a", 1), "left")}
    assert copy.text() == "aXc"
    assert copy.delete(0, 3)[1] == {("a", 0), ("a", 2), ("a", 3)}
    assert copy.text() == "" and len(copy.letters) == 4
    copy.insert(0, "new")
    assert copy.text() == "new"


def test_one_copy_alone_behaves_like_a_list():
    rng = random.Random(0)
    copy, real = Copy("a"), []
    for _ in range(400):
        place = rng.randint(0, len(real))
        if rng.random() < 0.6:
            text = "".join(rng.choices("abcdef", k=rng.randint(0, 4)))
            copy.insert(place, text)
            real[place:place] = text
        else:
            count = rng.randint(0, min(5, len(real) - place))
            copy.delete(place, count)
            del real[place : place + count]
        assert copy.text() == "".join(real)


def test_two_words_at_the_same_place_do_not_mix():
    ann, bob = Copy("ann"), Copy("bob")
    bob.merge(*ann.insert(0, "[]"))
    for i, char in enumerate("milk"):
        ann.insert(1 + i, char)
    for char in reversed("bread"):
        bob.insert(1, char)
    ann.merge(bob.letters, bob.gone)
    bob.merge(ann.letters, ann.gone)
    assert ann.text() == bob.text() == "[milkbread]"


def test_what_is_written_into_a_removed_part_stays():
    ann, bob = Copy("ann"), Copy("bob")
    bob.merge(*ann.insert(0, "one two three"))
    removed = ann.delete(4, 4)
    written = bob.insert(7, "!")
    ann.merge(*written)
    bob.merge(*removed)
    assert ann.text() == bob.text() == "one !three"


def test_changes_can_come_in_any_order():
    ann = Copy("ann")
    first = ann.insert(0, "ac")
    second = ann.insert(1, "b")
    third = ann.delete(0, 1)
    bob = Copy("bob")
    seen = []
    for change in (third, second, first, third, first):
        bob.merge(*change)
        seen.append(bob.text())
    assert seen == ["", "", "bc", "bc", "bc"]


def test_a_change_and_a_copy_share_nothing():
    ann, bob = Copy("ann"), Copy("bob")
    change = ann.insert(0, "abc")
    removed = ann.delete(0, 1)
    bob.merge(ann.letters, ann.gone)
    bob.insert(2, "xyz")
    bob.delete(0, 2)
    ann.insert(2, "more")
    ann.delete(0, 1)
    assert len(change[0]) == 3 and change[1] == set()
    assert removed == ({}, {("ann", 0)})
    assert ann.text() == "cmore" and bob.text() == "xyz"


def test_three_people_end_with_the_same_text():
    rng = random.Random(1)
    for _ in range(8):
        copies = [Copy(name) for name in "abc"]
        ways = {(i, j): [] for i in range(3) for j in range(3) if i != j}
        seen = []
        for _ in range(60):
            i = rng.randrange(3)
            copy = copies[i]
            length = len(copy.text())
            place = rng.randint(0, length)
            if rng.random() < 0.7:
                change = copy.insert(place, rng.choice(("x", "yz", "hello")))
            else:
                change = copy.delete(place, rng.randint(0, min(6, length - place)))
            for (a, _), way in ways.items():
                if a == i:
                    way.append(change)
            a, b = rng.choice(list(ways))
            for change in rng.sample(ways[a, b], len(ways[a, b]) // 2):
                copies[b].merge(*change)
            seen.append(order(copies[b].letters))
        for (_, b), way in ways.items():
            for change in rng.sample(way, len(way)):
                copies[b].merge(*change)
        assert copies[0].text() == copies[1].text() == copies[2].text()
        assert copies[0].letters == copies[1].letters == copies[2].letters
        at = {name: i for i, name in enumerate(order(copies[0].letters))}
        assert len(at) == len(copies[0].letters)
        for names in seen:
            places = [at[name] for name in names]
            assert places == sorted(places)


def test_a_long_text_needs_no_recursion():
    ann, bob = Copy("ann"), Copy("bob")
    start = time.thread_time()
    text = "never gets mixed " * 1200
    bob.merge(*ann.insert(0, text))
    ann.merge(*bob.insert(10_000, "in the middle"))
    assert ann.text() == text[:10_000] + "in the middle" + text[10_000:]
    assert time.thread_time() - start < 3
