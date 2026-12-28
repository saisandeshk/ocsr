def plan(
    chances: list[float], night: float, live: float, room: int
) -> tuple[list[int], float]:
    """Whose results should be calculated tonight,
    and what everybody together will probably cost."""
    worth = [i for i, p in enumerate(chances) if p * live > night]
    chosen = sorted(sorted(worth, key=lambda i: -chances[i])[:room])
    tonight = set(chosen)
    return chosen, sum(
        night if i in tonight else p * live for i, p in enumerate(chances)
    )
