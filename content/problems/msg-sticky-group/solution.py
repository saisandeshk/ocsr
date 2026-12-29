from itertools import islice


def assign(
    partitions: int, members: list[str], before: dict[str, list[int]]
) -> dict[str, list[int]]:
    """An even distribution in which as few partitions as possible change hands."""
    each, more = divmod(partitions, len(members))
    by_size = sorted(members, key=lambda name: -len(before.get(name, ())))
    room = {name: each + (place < more) for place, name in enumerate(by_size)}
    result = {name: list(before.get(name, ()))[: room[name]] for name in members}
    kept = set().union(*result.values())
    free = (p for p in range(partitions) if p not in kept)
    for name, own in result.items():
        own += islice(free, room[name] - len(own))
        own.sort()
    return result
