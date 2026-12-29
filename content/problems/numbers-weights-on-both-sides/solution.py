def digits(n: int) -> list[int]:
    """The digits -1, 0 and 1 of n for the places 1, 3, 9, ..., the lowest first."""
    found = []
    while n != 0:
        digit = (n + 1) % 3 - 1
        found.append(digit)
        n = (n - digit) // 3
    return found


def value(digits: list[int]) -> int:
    """The number with these digits."""
    return sum(digit * 3**place for place, digit in enumerate(digits))


def weigh(n: int) -> tuple[list[int], list[int]]:
    """The weights next to a thing of weight n, and those on the other pan."""
    places = list(enumerate(digits(n)))
    beside = [3**place for place, digit in places if digit == -1]
    other = [3**place for place, digit in places if digit == 1]
    return beside, other
