from _load import load_solution

mod = load_solution(__file__)
turns, path, end = mod.turns, mod.path, mod.end


def fold(n):
    """Folds a real strip: layers of numbered pieces, each one face up or face down."""
    size = 2**n
    stack = [[(k, 1)] for k in range(size)]  # at each place, the layers from below
    folds = [None] * (size + 1)
    while len(stack) > 1:
        middle = len(stack) // 2
        # The pieces that meet in the middle get a fold. It turns left if the paper
        # lies there with its face up.
        for (a, up), (b, _) in zip(stack[middle - 1], stack[middle]):
            folds[max(a, b)] = "L" if up == 1 else "R"
        left, right = stack[:middle], stack[middle:][::-1]
        stack = [low + [(k, -up) for k, up in reversed(high)]
                 for low, high in zip(left, right)]
    return "".join(folds[1:size])


def test_the_first_folds_by_hand():
    assert [turns(n) for n in range(4)] == ["", "L", "LLR", "LLRLLRR"]


def test_the_turns_are_those_of_folded_paper():
    for n in range(1, 11):
        assert turns(n) == fold(n), n


def test_the_turns_by_the_rule_of_the_number():
    for k, turn in enumerate(turns(12), 1):
        while k % 2 == 0:
            k //= 2
        assert turn == ("L" if k % 4 == 1 else "R")


def test_the_path_of_a_strip_without_folds():
    assert list(path(0)) == [0, 1]


def test_the_path_follows_the_turns():
    for n in range(1, 9):
        points = path(n)
        assert len(points) == 2**n + 1 and points[:2] == [0, 1]
        steps = [q - p for p, q in zip(points, points[1:])]
        assert all(abs(step) == 1 for step in steps)
        for before, after, turn in zip(steps, steps[1:], turns(n)):
            # The cross product tells left from right.
            cross = before.real * after.imag - before.imag * after.real
            assert cross == (1 if turn == "L" else -1)


def test_no_edge_is_used_twice():
    points = path(13)
    edges = {frozenset(edge) for edge in zip(points, points[1:])}
    assert len(edges) == 2**13


def test_the_end_is_the_last_point_of_the_path():
    for n in range(15):
        last = path(n)[-1]
        assert tuple(end(n)) == (last.real, last.imag), n


def test_the_end_after_a_thousand_folds():
    x, y = end(1000)
    assert type(x) is int and type(y) is int
    assert (x, y) == (2**500, 0)
    x, y = end(999)
    assert x * x + y * y == 2**999
