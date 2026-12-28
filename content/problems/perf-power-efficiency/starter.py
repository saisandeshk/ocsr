Chip = dict[str, float]


def run(chip: Chip, clock: float, cycles: float, memory: float) -> tuple[float, float]:
    """Seconds and joules for a job with so many cycles of arithmetic and `memory`
    seconds of waiting, at this clock."""
    ...


def best_clock(
    chip: Chip, cycles: float, memory: float, clocks: list[float], limit: float
) -> float | None:
    """The clock that needs the least energy and is done within `limit` seconds,
    or None if none is."""
    ...


# Ready to use:

CHIP = {"top": 2e9, "idle": 100.0, "work": 600.0}
