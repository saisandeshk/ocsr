def leave(times: list[list[float]], room: list[int]) -> list[list[float]]:
    """When each piece leaves each step."""
    left: list[list[float]] = []
    for i, needed in enumerate(times):
        now, own = 0, []
        for j, duration in enumerate(needed):
            free = left[i - 1][j] if i else 0
            now = max(now, free) + duration
            if j < len(room) and i > room[j]:
                now = max(now, left[i - room[j] - 1][j + 1])
            own.append(now)
        left.append(own)
    return left
