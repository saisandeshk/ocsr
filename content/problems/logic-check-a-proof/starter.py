Formula = str | tuple
Line = tuple


def first_fault(given: list[Formula], proof: list[Line]) -> int | None:
    """The position of the first line that does not follow, or None if all do."""
    ...


def proves(given: list[Formula], proof: list[Line], claim: Formula) -> bool:
    """Whether the proof is without fault and ends with the claim."""
    ...
