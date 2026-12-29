import random
import time

from _load import load_solution

mod = load_solution(__file__)
join, leaf, node, read = mod.join, mod.leaf, mod.node, mod.read
repeat, split = mod.repeat, mod.split


def check(rope, text=None):
    """The rope is balanced, all its numbers are right, and it has this text."""
    seen = set()

    def visit(r):
        if id(r) in seen:
            return
        seen.add(id(r))
        if r.height == 0:
            assert r.left is r.right is None and len(r.text) == r.length > 0
            return
        visit(r.left)
        visit(r.right)
        assert abs(r.left.height - r.right.height) <= 1
        assert r.height == 1 + max(r.left.height, r.right.height)
        assert r.length == r.left.length + r.right.length

    if rope is not None:
        visit(rope)
    if text is not None:
        assert read(rope, 0, len(text)) == text and (rope.length if rope else 0) == len(
            text
        )


def full(text):
    """A balanced rope with a leaf for each letter."""
    if len(text) < 2:
        return leaf(text) if text else None
    middle = len(text) // 2
    return node(full(text[:middle]), full(text[middle:]))


def test_read_returns_any_part_of_a_text():
    text = "abcdefghijk"
    ropes = [
        full(text),
        node(leaf("abcd"), node(leaf("e"), leaf("fghijk"))),
        leaf(text),
    ]
    for rope in ropes:
        for i in range(12):
            for j in range(i, 12):
                assert read(rope, i, j) == text[i:j]
    assert read(None, 0, 0) == ""


def test_read_does_not_visit_what_is_not_asked_for():
    rope = leaf("ab")
    for _ in range(60):
        rope = node(rope, rope)
    begin = time.thread_time()
    assert read(rope, 2**60 + 1, 2**60 + 6) == "babab"
    assert read(rope, 2**61 - 3, 2**61) == "bab"
    assert time.thread_time() - begin < 0.5


def test_join_of_similar_heights_is_one_node():
    joined = join(leaf("ab"), leaf("c"))
    check(joined, "abc")
    assert joined.height == 1
    assert join(None, None) is None
    check(join(None, leaf("x")), "x")
    check(join(leaf("x"), None), "x")


def test_join_keeps_the_balance_for_all_heights():
    letters = "abcdefghijklmnopqrstuvwxyz" * 3
    for n in (1, 2, 3, 5, 8, 13, 21, 34, 55):
        for m in (1, 2, 3, 5, 8, 13, 21, 34, 55):
            a, b = letters[:n], letters[-m:]
            check(join(full(a), full(b)), a + b)


def test_letters_joined_one_by_one_make_a_low_tree():
    text = "".join(random.Random(1).choices("abc", k=3000))
    forward = backward = None
    for letter in text:
        forward = join(forward, leaf(letter))
    for letter in reversed(text):
        backward = join(leaf(letter), backward)
    for rope in (forward, backward):
        check(rope, text)
        assert rope.height <= 16


def test_random_joins_and_splits_agree_with_strings():
    rng = random.Random(2)
    ropes = [(None, ""), (leaf("abc"), "abc"), (full("defghij"), "defghij")]
    for _ in range(600):
        (a, x), (b, y) = rng.choice(ropes), rng.choice(ropes)
        if rng.random() < 0.5 and len(x) + len(y) < 400:
            ropes.append((join(a, b), x + y))
            check(*ropes[-1])
        else:
            i = rng.randint(0, len(x))
            first, second = split(a, i)
            check(first, x[:i])
            check(second, x[i:])
            ropes += [(first, x[:i]), (second, x[i:])]
            check(a, x)


def test_split_at_the_ends_gives_an_empty_side():
    rope = full("abcde")
    assert split(rope, 0)[0] is None and split(rope, 5)[1] is None
    check(split(rope, 0)[1], "abcde")
    check(split(rope, 5)[0], "abcde")
    assert split(None, 0) == (None, None)


def test_repeat_for_small_and_huge_numbers():
    for times in (0, 1, 2, 3, 7, 100):
        check(repeat(full("abc"), times), "abc" * times)
    assert repeat(None, 5) is None
    begin = time.thread_time()
    rope = repeat(leaf("abc"), 10**18)
    check(rope)
    assert rope.length == 3 * 10**18 and rope.height <= 87
    assert time.thread_time() - begin < 0.5


def test_many_edits_in_a_huge_text_are_quick_and_keep_the_old_one():
    rng, rope = random.Random(3), repeat(leaf("ab"), 10**17)
    begin, versions = time.thread_time(), [rope]
    for i in range(300):
        at = rng.randrange(rope.length)
        first, second = split(rope, at)
        rope = join(join(first, leaf(f"<{i}>")), split(second, rng.randrange(1000))[1])
        assert read(rope, at, at + len(f"<{i}>")) == f"<{i}>"
        versions.append(rope)
    assert time.thread_time() - begin < 2
    check(rope)
    assert versions[0].length == 2 * 10**17
    assert read(versions[0], at - at % 2, at - at % 2 + 4) == "abab"
