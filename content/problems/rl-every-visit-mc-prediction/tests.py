import numpy as np
import pytest

from _load import load_solution

visit_values = load_solution(__file__).visit_values


def slowly(episodes, gamma, every):
    """The same from the definition: the whole rest of the episode for each visit."""
    seen = {}
    for episode in episodes:
        for t, (state, _) in enumerate(episode):
            if every or state not in [s for s, _ in episode[:t]]:
                rest = sum(gamma**k * r for k, (_, r) in enumerate(episode[t:]))
                seen.setdefault(state, []).append(rest)
    return {s: sum(x) / len(x) for s, x in seen.items()}


def test_a_state_that_comes_once_gets_its_return():
    episode = [("a", 1.0), ("b", 2.0), ("c", 4.0)]
    for every in (True, False):
        assert visit_values([episode], 0.5, every) == pytest.approx(
            {"a": 3.0, "b": 4.0, "c": 4.0}
        )


def test_a_state_that_comes_twice_shows_the_difference():
    episode = [("a", 1.0), ("b", 0.0), ("a", 5.0)]
    # From the first visit 6 are to come, from the second one 5.
    assert visit_values([episode], 1.0, True) == pytest.approx({"a": 5.5, "b": 5.0})
    assert visit_values([episode], 1.0, False) == pytest.approx({"a": 6.0, "b": 5.0})


def test_first_visit_means_the_first_one_of_each_episode():
    episodes = [[("a", 1.0), ("a", 1.0)], [("a", 7.0)]]
    assert visit_values(episodes, 1.0, False) == pytest.approx({"a": 4.5})
    assert visit_values(episodes, 1.0, True) == pytest.approx({"a": 10 / 3})


def test_nothing_visited_gives_nothing():
    assert (
        visit_values([], 0.9, True) == {} and visit_values([[], []], 0.9, False) == {}
    )
    assert visit_values([[], [((0, 1), 3.0)]], 0.9, True) == {(0, 1): 3.0}


def test_random_walks_agree_with_the_definition():
    rng = np.random.default_rng(0)
    episodes = [
        [
            (int(rng.integers(4)), float(rng.normal()))
            for _ in range(rng.integers(1, 15))
        ]
        for _ in range(20)
    ]
    for gamma in (0.0, 0.8, 1.0):
        for every in (True, False):
            assert visit_values(episodes, gamma, every) == pytest.approx(
                slowly(episodes, gamma, every)
            )


def test_a_single_game_is_half_right_with_every_visit():
    rng = np.random.default_rng(1)
    logs = [[("runs", 1.0)] * int(rng.geometric(0.05)) for _ in range(3000)]
    alone = {
        e: np.mean([visit_values([log], 1.0, e)["runs"] for log in logs])
        for e in (True, False)
    }
    assert alone[False] == pytest.approx(20, abs=1.5) and alone[True] == pytest.approx(
        10.5, abs=0.8
    )
    assert visit_values(logs, 1.0, True)["runs"] == pytest.approx(20, abs=2)


def test_a_long_episode_is_no_trouble():
    episode = [(t % 7, 1.0) for t in range(100_000)]
    got = visit_values([episode], 1.0, False)
    assert got == {s: 100_000.0 - s for s in range(7)}


def test_the_episodes_stay_as_they_were():
    episodes = [[("a", 1.0), ("b", 2.0)], [("b", 3.0)]]
    visit_values(episodes, 0.9, True)
    assert episodes == [[("a", 1.0), ("b", 2.0)], [("b", 3.0)]]
