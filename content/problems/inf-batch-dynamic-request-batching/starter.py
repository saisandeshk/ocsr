def make_batches(lengths: list[int], most: int) -> list[list[int]]:
    """The positions of the texts in batches, from short to long.

    No table has more than most places if avoidable.
    """
    ...


def padding_share(lengths: list[int], batches: list[list[int]]) -> float:
    """The share of the places in all tables that is padding, from 0 to 1."""
    ...
