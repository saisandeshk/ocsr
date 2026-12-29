from typing import NamedTuple


class Rope(NamedTuple):
    length: int
    height: int
    left: "Rope | None"
    right: "Rope | None"
    text: str

    def __repr__(self) -> str:
        return f"<rope of {self.length} letters, height {self.height}>"


def read(rope: Rope | None, start: int, stop: int) -> str:
    """returns: the letters from start to before stop"""
    ...


def join(a: Rope | None, b: Rope | None) -> Rope | None:
    """returns: a balanced rope with the text of a and then the text of b"""
    ...


def split(rope: Rope | None, i: int) -> tuple[Rope | None, Rope | None]:
    """returns: balanced ropes with the first i letters and with the rest"""
    ...


def repeat(rope: Rope | None, times: int) -> Rope | None:
    """returns: a balanced rope with the same text several times in a row"""
    ...


# Ready to use:


def leaf(text: str) -> Rope:
    """returns: a rope of height 0 for a text of at least one letter"""
    return Rope(len(text), 0, None, None, text)


def node(left: Rope, right: Rope) -> Rope:
    """returns: a rope with these two children, balanced or not"""
    height = 1 + max(left.height, right.height)
    return Rope(left.length + right.length, height, left, right, "")
