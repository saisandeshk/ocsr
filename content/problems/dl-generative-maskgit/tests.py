import numpy as np

from _load import load_solution

mod = load_solution(__file__)
left_open, fill, knows = mod.left_open, mod.fill, mod.knows


class Dice:
    """Gives the prepared rows in place of random ones."""

    def __init__(self, *rows):
        self.rows = [np.array(r) for r in rows]

    def random(self, size):
        row = self.rows.pop(0)
        assert np.prod(size) == len(row), "one number for each place"
        return row


def test_the_counts_follow_the_cosine():
    assert left_open(256, 8) == [251, 236, 212, 181, 142, 97, 49, 0]
    assert (
        left_open(12, 1) == [0]
        and left_open(12, 3) == [10, 6, 0]
        and left_open(0, 2) == [0, 0]
    )


def test_one_step_draws_every_place_by_its_probability():
    p = np.array([[0.2, 0.5, 0.3], [0.2, 0.5, 0.3], [0.2, 0.5, 0.3], [0.0, 0.0, 1.0]])
    got = fill(lambda t: p, np.full(4, -1), 1, Dice([0.1, 0.3, 0.9, 0.0]))
    assert got.tolist() == [0, 1, 2, 2] and np.issubdtype(got.dtype, np.integer)


def test_the_surest_places_are_filled_first():
    seen = []
    p = np.array([[0.6, 0.4], [0.1, 0.9], [0.7, 0.3], [0.5, 0.5]])
    # The draws are 0, 1, 1, 0 with the confidences 0.6, 0.9, 0.3, 0.5.
    # After step 1 of 2, two of four are open.
    fill(
        lambda t: seen.append(t.copy()) or p,
        np.full(4, -1),
        2,
        Dice([0.5, 0.5, 0.8, 0.1], [0.5] * 4),
    )
    assert [s.tolist() for s in seen] == [[-1, -1, -1, -1], [0, 1, -1, -1]]


def test_an_equal_confidence_goes_to_the_left():
    seen = []
    fill(
        lambda t: seen.append(t.copy()) or np.full((6, 2), 0.5),
        np.full(6, -1),
        2,
        Dice([0.0] * 6, [0.0] * 6),
    )
    # floor(6 * cos(45 degrees)) = 4 are left.
    assert seen[1].tolist() == [0, 0, -1, -1, -1, -1]


def test_what_stands_there_is_kept_and_not_counted():
    seen = []
    p = np.array([[0.0, 1.0]] * 6)
    tokens = np.array([-1, 0, -1, 0, -1, -1])
    got = fill(
        lambda t: seen.append(t.copy()) or p, tokens, 2, np.random.default_rng(0)
    )
    # Four are open, and floor(4 * 0.707) = 2 after the first step.
    assert seen[1].tolist() == [1, 0, 1, 0, -1, -1] and got.tolist() == [
        1,
        0,
        1,
        0,
        1,
        1,
    ]
    assert tokens.tolist() == [-1, 0, -1, 0, -1, -1]


def test_the_network_is_asked_once_in_each_step():
    calls = []
    got = fill(
        lambda t: calls.append(1) or np.full((9, 4), 0.25),
        np.full(9, -1),
        5,
        np.random.default_rng(1),
    )
    assert len(calls) == 5 and ((got >= 0) & (got < 4)).all()


def test_places_filled_together_do_not_know_of_each_other():
    pictures = np.array([[0, 1, 0, 1, 0, 1, 0, 1], [1, 0, 1, 0, 1, 0, 1, 0]])
    whole = {}
    for steps in (1, 2, 4):
        rng = np.random.default_rng(2)
        rows = [
            fill(knows(pictures, 2), np.full(8, -1), steps, rng) for _ in range(400)
        ]
        whole[steps] = np.mean([(r == pictures).all(axis=1).any() for r in rows])
    # floor(8 * cos(45 degrees)) = 5: three coins have to agree, 2 / 2 ** 3.
    assert whole[1] < 0.05 and abs(whole[2] - 0.25) < 0.07 and whole[4] == 1.0


def test_a_covered_piece_is_painted_to_fit():
    pictures = np.array([[2, 2, 0, 0, 2], [1, 1, 0, 1, 1]])
    got = fill(
        knows(pictures, 3), np.array([1, -1, -1, -1, 1]), 3, np.random.default_rng(3)
    )
    assert got.tolist() == [1, 1, 0, 1, 1]
