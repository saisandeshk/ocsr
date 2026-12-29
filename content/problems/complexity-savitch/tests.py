import random

from _load import load_solution

mod = load_solution(__file__)
reach, connected = mod.reach, mod.connected


def chain(a, b):
    return b == a + 1


def within(edges, n, u, v, steps):
    """The usual search: all points that so many steps lead to."""
    seen = {u}
    for _ in range(steps):
        seen |= {b for a in seen for b in range(n) if (a, b) in edges}
    return v in seen


def test_without_halving_there_is_one_question():
    assert reach(chain, 4, 1, 2, 0) == (True, 1)
    assert reach(chain, 4, 1, 1, 0) == (True, 1)
    assert reach(chain, 4, 2, 1, 0) == (False, 1)
    assert reach(chain, 4, 0, 2, 0) == (False, 1)


def test_the_questions_of_a_small_chain():
    # Middle 0: yes, no. Middle 1: yes, yes. With the first question, that is 5.
    assert reach(chain, 3, 0, 2, 1) == (True, 5)
    # Middles 0 and 1 fail at once, middle 2 with its right half.
    assert reach(chain, 3, 2, 0, 1) == (False, 5)


def test_the_same_point_is_no_shortcut():
    # Middle 0: no. Middle 1: yes, yes.
    assert reach(chain, 3, 1, 1, 1) == (True, 4)


def test_a_way_that_is_one_step_too_long():
    for k in (1, 2, 3):
        n = 2**k + 2
        assert reach(chain, n, 0, 2**k, k)[0] is True
        assert reach(chain, n, 0, 2**k + 1, k)[0] is False


def test_a_shorter_way_counts_too():
    assert [reach(chain, 6, 0, v, 2)[0] for v in range(6)] == [True] * 5 + [False]


def test_a_graph_with_one_or_two_points():
    assert connected(chain, 1, 0, 0) == (True, 1)
    assert connected(chain, 2, 0, 1) == (True, 1)
    assert connected(chain, 2, 1, 0) == (False, 1)


def test_the_longest_way_is_found():
    for n in range(2, 11):
        assert connected(chain, n, 0, n - 1)[0] is True
        assert connected(chain, n, n - 1, 0)[0] is False


def test_halving_stops_as_soon_as_it_can():
    # 5 points need k = 2, and 6 points need k = 3.
    assert connected(chain, 5, 0, 4) == reach(chain, 5, 0, 4, 2)
    assert connected(chain, 6, 0, 5) == reach(chain, 6, 0, 5, 3)


def test_random_graphs_agree_with_a_search_that_marks():
    rng = random.Random(2)
    for _ in range(40):
        n = rng.randint(2, 6)
        edges = {(a, b) for a in range(n) for b in range(n) if rng.random() < 0.25}
        edge = lambda a, b: (a, b) in edges
        u, v, k = rng.randrange(n), rng.randrange(n), rng.randint(0, 2)
        assert reach(edge, n, u, v, k)[0] == within(edges, n, u, v, 2**k)
        assert connected(edge, n, u, v)[0] == within(edges, n, u, v, n)


def test_the_price_is_paid_in_calls():
    # Without any edge, each question has n + 1 below it: n left halves, and one right.
    nothing = lambda a, b: False
    want = 1
    for k in range(1, 4):
        want = 1 + (8 + 1) * want
        # A left half that is true ends early, so it is less than that.
        found, calls = reach(nothing, 8, 0, 7, k)
        assert not found and want / 2 < calls <= want
