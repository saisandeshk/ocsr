def in_flight(rtt: float, bandwidth: float) -> float:
    """The number of bytes on the way at the same time if the line is full."""
    ...


def load_time(
    size: int, rtt: float, bandwidth: float, first: int = 14600, trips: int = 0
) -> float:
    """The time from the click until the last byte has arrived."""
    ...
