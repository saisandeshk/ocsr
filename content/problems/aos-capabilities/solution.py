from dataclasses import dataclass

@dataclass
class Capability:
    """The right to do some things with one object, and where it was copied from."""

    thing: object
    rights: frozenset[str]
    parent: tuple[str, int] | None


class Kernel:
    """Keeps the capabilities of all processes. They only know the numbers of theirs."""

    def __init__(self):
        """A kernel without any capability."""
        self.held: dict[tuple[str, int], Capability] = {}  # older ones first
        self.count: dict[str, int] = {}

    def create(self, process: str, thing: object, rights: str) -> int:
        """Gives a process the first capability for a thing. Returns its number."""
        return self._add(process, Capability(thing, frozenset(rights), None))

    def use(self, process: str, number: int, right: str) -> object:
        """The thing behind a capability, if it allows this."""
        capability = self._find(process, number)
        if right not in capability.rights:
            raise Denied(f"no right {right}")
        return capability.thing

    def grant(self, process: str, number: int, to: str, rights: str) -> int:
        """Gives another process a copy with these rights. Returns the number there."""
        capability = self._find(process, number)
        if "g" not in capability.rights or not capability.rights.issuperset(rights):
            raise Denied("more than there is to give")
        copy = Capability(capability.thing, frozenset(rights), (process, number))
        return self._add(to, copy)

    def revoke(self, process: str, number: int) -> None:
        """Takes back all copies, and the copies of the copies."""
        self._find(process, number)
        gone = {(process, number)}
        for place, capability in self.held.items():
            if capability.parent in gone:
                gone.add(place)
        for place in gone - {(process, number)}:
            del self.held[place]

    def delete(self, process: str, number: int) -> None:
        """Gives up one capability. Its copies stay, below what it was copied from."""
        parent = self._find(process, number).parent
        del self.held[process, number]
        for capability in self.held.values():
            if capability.parent == (process, number):
                capability.parent = parent

    def _find(self, process: str, number: int) -> Capability:
        if (process, number) not in self.held:
            raise Denied("no such capability")
        return self.held[process, number]

    def _add(self, process: str, capability: Capability) -> int:
        number = self.count.get(process, 0)
        self.count[process] = number + 1
        self.held[process, number] = capability
        return number


# Ready to use:


class Denied(Exception):
    """The kernel says no."""
