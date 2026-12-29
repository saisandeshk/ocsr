def hits(requests: list[int], frames: int, k: int = 1, together: int = 0) -> list[bool]:
    """For each request, whether its page was in memory. The page to go is the one
    whose k-th last use is the longest ago."""
    ...
