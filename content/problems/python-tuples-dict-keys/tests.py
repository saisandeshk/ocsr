import random

from _load import load_solution

mod = load_solution(__file__)
step, repeats = mod.step, mod.repeats

BAR = {(0, 0), (0, 1), (0, 2)}
BLOCK = {(5, 5), (5, 6), (6, 5), (6, 6)}
GLIDER = {(0, 1), (1, 2), (2, 0), (2, 1), (2, 2)}


def table_step(alive, size):
    """The same rules on a table with a wide border."""
    grid = [[(r, c) in alive for c in range(size)] for r in range(size)]
    out = set()
    for r in range(1, size - 1):
        for c in range(1, size - 1):
            n = (
                sum(grid[r + a][c + b] for a in (-1, 0, 1) for b in (-1, 0, 1))
                - grid[r][c]
            )
            if n == 3 or n == 2 and grid[r][c]:
                out.add((r, c))
    return out


def test_a_bar_of_three_turns():
    assert step(BAR) == {(-1, 1), (0, 1), (1, 1)} and step(step(BAR)) == BAR


def test_a_block_stays_and_lonely_cells_die():
    assert (
        step(BLOCK) == BLOCK
        and step({(3, 3)}) == set()
        and step({(0, 0), (0, 1)}) == set()
        and step(set()) == set()
    )


def test_a_glider_crosses_the_corner_into_negative_numbers():
    alive = {(-r, -c) for r, c in GLIDER}
    for _ in range(4 * 30):
        alive = step(alive)
    assert alive == {(-r - 30, -c - 30) for r, c in GLIDER}


def test_random_worlds_agree_with_a_table():
    rng = random.Random(0)
    for _ in range(20):
        alive = {(rng.randrange(4, 12), rng.randrange(4, 12)) for _ in range(30)}
        assert step(alive) == table_step(alive, 16)


def test_cells_that_are_far_apart_cost_nothing():
    far = {(r + 10**12, c - 10**12) for r, c in BAR}
    assert step(BAR | far) == step(BAR) | step(far)


def test_the_set_that_came_in_stays():
    alive = set(GLIDER)
    step(alive)
    repeats(alive, 5)
    assert alive == GLIDER


def test_what_stays_and_what_blinks():
    assert (
        repeats(BLOCK, 5) == (0, 1)
        and repeats(BAR, 5) == (0, 2)
        and repeats(set(), 5) == (0, 1)
    )


def test_a_world_that_first_changes_and_then_blinks():
    # A row of four becomes a beehive after two steps,
    # a T of four ends as four blinking bars.
    assert repeats({(0, c) for c in range(4)}, 10) == (2, 3)
    assert repeats({(0, 0), (0, 1), (0, 2), (1, 1)}, 20) == (9, 11)


def test_a_glider_never_returns_to_its_place():
    assert repeats(GLIDER, 60) is None


def test_the_limit_is_the_last_generation_that_counts():
    assert repeats(BAR, 2) == (0, 2) and repeats(BAR, 1) is None
