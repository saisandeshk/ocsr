def syndrome(word: list[int]) -> int:
    """The exclusive or of all places with a 1, counted from 1."""
    result = 0
    for place, bit in enumerate(word, start=1):
        if bit:
            result ^= place
    return result


def _is_check(place: int) -> bool:
    return place & (place - 1) == 0


def encode(data: list[int]) -> list[int]:
    """The word of the code with the data at the places that are no power of two."""
    rest, word = list(data), []
    while rest:
        word.append(0 if _is_check(len(word) + 1) else rest.pop(0))
    wrong = syndrome(word)
    return [int(bool(wrong & place)) if _is_check(place) else bit
            for place, bit in enumerate(word, start=1)]


def repair(word: list[int]) -> list[int]:
    """The word of the code that differs in at most one place."""
    wrong = syndrome(word)
    return [bit ^ (place == wrong) for place, bit in enumerate(word, start=1)]


def read(word: list[int]) -> list[int]:
    """The data of a word in which at most one bit has flipped."""
    word = repair(word)
    return [bit for place, bit in enumerate(word, start=1) if not _is_check(place)]
