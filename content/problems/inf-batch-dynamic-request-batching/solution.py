def make_batches(lengths: list[int], most: int) -> list[list[int]]:
    """The positions of the texts in batches, from short to long.

    No table has more than most places if avoidable.
    """
    batches: list[list[int]] = []
    for i in sorted(range(len(lengths)), key=lambda i: lengths[i]):
        if batches and (len(batches[-1]) + 1) * lengths[i] <= most:
            batches[-1].append(i)
        else:
            batches.append([i])
    return batches


def padding_share(lengths: list[int], batches: list[list[int]]) -> float:
    """The share of the places in all tables that is padding, from 0 to 1."""
    places = sum(len(batch) * max(lengths[i] for i in batch) for batch in batches)
    words = sum(lengths[i] for batch in batches for i in batch)
    return 1 - words / places if places else 0.0
