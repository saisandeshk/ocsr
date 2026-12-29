from collections import Counter
from itertools import combinations


def crossings(commits: list[set[str]], owner: dict[str, str]) -> int:
    """How many commits touch the files of more than one team."""
    return sum(len({owner[file] for file in files}) > 1 for files in commits)


def hidden_ties(
    commits: list[set[str]], owner: dict[str, str], least: int, largest: int
) -> list[tuple[str, str, float]]:
    """Pairs of files of different teams that often change together."""
    alone, together = Counter(), Counter()
    for files in commits:
        if len(files) <= largest:
            alone.update(files)
            together.update(combinations(sorted(files), 2))
    ties = [
        (a, b, both / (alone[a] + alone[b] - both))
        for (a, b), both in together.items()
        if both >= least and owner[a] != owner[b]
    ]
    return sorted(ties, key=lambda tie: (-tie[2], tie[0], tie[1]))


def best_move(
    commits: list[set[str]], owner: dict[str, str]
) -> tuple[str, str, int] | None:
    """The change of ownership of one file that saves the most crossings."""
    saved, cost = Counter(), Counter()
    for files in commits:
        teams = Counter(owner[file] for file in files)
        if len(teams) == 1 and len(files) > 1:
            cost.update(files)
        elif len(teams) == 2:
            for file in files:
                if teams[owner[file]] == 1:
                    (other,) = teams.keys() - {owner[file]}
                    saved[file, other] += 1
    moves = [(cost[file] - n, file, team) for (file, team), n in saved.items()]
    change, file, team = min(moves, default=(0, "", ""))
    return (file, team, -change) if change < 0 else None
