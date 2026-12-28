from collections import defaultdict
from collections.abc import Hashable


def visit_values(
    episodes: list[list[tuple[Hashable, float]]], gamma: float, every: bool
) -> dict[Hashable, float]:
    """The mean return of each state, over every visit or over the first
    one of each episode. An episode is a list of (state, reward)."""
    total, count = defaultdict(float), defaultdict(int)
    for episode in episodes:
        first = {}
        for t, (state, _) in enumerate(episode):
            first.setdefault(state, t)
        to_come = 0.0
        for t in reversed(range(len(episode))):
            state, reward = episode[t]
            to_come = reward + gamma * to_come
            if every or first[state] == t:
                total[state] += to_come
                count[state] += 1
    return {state: total[state] / count[state] for state in total}
