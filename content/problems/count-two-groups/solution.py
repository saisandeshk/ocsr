from collections import Counter


def same_hands(people: int, handshakes: list[tuple[int, int]]) -> tuple[int, int]:
    """Two different people who shook the same number of hands."""
    hands = Counter(person for pair in handshakes for person in pair)
    seen = {}
    for person in range(people):
        if hands[person] in seen:
            return seen[hands[person]], person
        seen[hands[person]] = person


def block(numbers: list[int]) -> tuple[int, int]:
    """Places i < j with a sum of numbers[i:j] that is divisible by the length."""
    n, total, seen = len(numbers), 0, {0: 0}
    for j, x in enumerate(numbers, start=1):
        total = (total + x) % n
        if total in seen:
            return seen[total], j
        seen[total] = j


def two_groups(numbers: list[int]) -> tuple[list[int], list[int]]:
    """Two groups with the same sum that have no place in common."""
    # From each sum to the places that give it, as the bits of a number.
    choice = {0: 0}
    for k, x in enumerate(numbers):
        for total, places in list(choice.items()):
            more = places | 1 << k
            if total + x in choice:
                other = choice[total + x]
                common = more & other
                return tuple([y for i, y in enumerate(numbers) if one >> i & 1]
                             for one in (more ^ common, other ^ common))
            choice[total + x] = more
