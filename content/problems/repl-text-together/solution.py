from typing import NamedTuple

Id = tuple[str, int]


class Letter(NamedTuple):
    char: str
    parent: Id | None
    side: str


Change = tuple[dict[Id, Letter], set[Id]]


def order(letters: dict[Id, Letter]) -> list[Id]:
    children: dict[tuple[Id | None, str], list[Id]] = {}
    for name in sorted(letters, reverse=True):
        _, parent, side = letters[name]
        children.setdefault((parent, side), []).append(name)
    result = []
    todo = [(name, False) for name in children.get((None, "right"), [])]
    while todo:
        name, left_is_done = todo.pop()
        if left_is_done:
            result.append(name)
        else:
            todo += [(right, False) for right in children.get((name, "right"), [])]
            todo.append((name, True))
            todo += [(left, False) for left in children.get((name, "left"), [])]
    return result


class Copy:
    def __init__(self, name: str) -> None:
        self.name = name
        self.count = 0
        self.letters: dict[Id, Letter] = {}
        self.gone: set[Id] = set()

    def text(self) -> str:
        names = order(self.letters)
        return "".join(self.letters[x].char for x in names if x not in self.gone)

    def insert(self, place: int, text: str) -> Change:
        names = order(self.letters)
        visible = [x for x in names if x not in self.gone]
        parent, side = visible[place - 1] if place else None, "right"
        if any(x.parent == parent and x.side == "right" for x in self.letters.values()):
            parent, side = names[names.index(parent) + 1 if place else 0], "left"
        new = {}
        for char in text:
            name = (self.name, self.count)
            self.count += 1
            new[name] = Letter(char, parent, side)
            parent, side = name, "right"
        self.letters |= new
        return new, set()

    def delete(self, place: int, count: int) -> Change:
        visible = [x for x in order(self.letters) if x not in self.gone]
        gone = set(visible[place : place + count])
        self.gone |= gone
        return {}, gone

    def merge(self, letters: dict[Id, Letter], gone: set[Id]) -> None:
        self.letters |= letters
        self.gone |= gone
