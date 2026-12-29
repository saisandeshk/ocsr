from typing import NamedTuple


class Page:
    """Versions of rows in numbered slots. Indexes only know the first of each chain."""

    def __init__(self, room: int):
        self.room = room
        self.slots: list = []

    def insert(self, value: object, now: int) -> int | None:
        """Stores a new row and returns its slot, or None if there is no room."""
        return self._put(Row(value, now)) if self._has_room() else None

    def read(self, root: int, t: int) -> object:
        """What a reader at time t sees of the row, or None."""
        for i in self._chain(root):
            row = self.slots[i]
            if isinstance(row, Row) and row.since <= t:
                if row.until is None or t < row.until:
                    return row.value
        return None

    def update(self, root: int, value: object, now: int, oldest: int) -> bool:
        """Adds a version. Returns False if there is no room, even after clearing."""
        if not self._has_room():
            self.prune(oldest)
            if not self._has_room():
                return False
        last = self._chain(root)[-1]
        new = self._put(Row(value, now))
        self.slots[last] = self.slots[last]._replace(until=now, next=new)
        return True

    def delete(self, root: int, now: int) -> None:
        """Ends the newest version of the row."""
        last = self._chain(root)[-1]
        self.slots[last] = self.slots[last]._replace(until=now)

    def prune(self, oldest: int) -> None:
        """Clears the versions that no reader from `oldest` on can see."""
        slots = self.slots
        inner = {s.next for s in slots if isinstance(s, Row)}
        inner |= {s.to for s in slots if isinstance(s, Redirect)}
        for root, slot in enumerate(slots):
            if root in inner or not isinstance(slot, Row | Redirect):
                continue
            chain = self._chain(root)
            stays = [i for i in chain if self._is_needed(slots[i], oldest)]
            for i in chain:
                if i not in stays:
                    slots[i] = FREE
            if not stays:
                slots[root] = DEAD
            elif stays[0] != root:
                slots[root] = Redirect(stays[0])

    def _is_needed(self, slot, oldest):
        return isinstance(slot, Row) and (slot.until is None or slot.until > oldest)

    def _has_room(self):
        return sum(isinstance(s, Row) for s in self.slots) < self.room

    def _put(self, row):
        if FREE not in self.slots:
            self.slots.append(FREE)
        i = self.slots.index(FREE)
        self.slots[i] = row
        return i

    def _chain(self, root):
        """The numbers of all slots from the root to the newest version."""
        chain = [root]
        while True:
            slot = self.slots[chain[-1]]
            step = (
                slot.to if isinstance(slot, Redirect) else getattr(slot, "next", None)
            )
            if step is None:
                return chain
            chain.append(step)


# Ready to use:

FREE, DEAD = "free", "dead"


class Row(NamedTuple):
    """A version, valid from `since` until just before `until`."""

    value: object
    since: int
    until: int | None = None
    next: int | None = None


class Redirect(NamedTuple):
    """Nothing here: go on at slot `to`."""

    to: int
