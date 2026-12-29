def hits(requests: list[int], frames: int, k: int = 1, together: int = 0) -> list[bool]:
    """For each request, whether its page was in memory. The page to go is the one
    whose k-th last use is the longest ago."""
    memory: set[int] = set()
    last: dict[int, int] = {}  # page -> time of its last request
    uses: dict[int, list[int]] = {}  # page -> when its last k uses began
    found = []
    for t, page in enumerate(requests):
        found.append(page in memory)
        if page not in memory and len(memory) == frames:
            memory.remove(
                min(
                    memory,
                    key=lambda p: (uses[p][-k] if len(uses[p]) == k else -1, last[p]),
                )
            )
        memory.add(page)
        if page not in last or t - last[page] > together:
            uses[page] = [*uses.get(page, []), t][-k:]
        last[page] = t
    return found
