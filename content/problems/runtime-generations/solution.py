from collections.abc import Iterable
from typing import NamedTuple


class Ref(NamedTuple):
    space: str
    at: int


Value = int | Ref


def evacuate(
    source: str, target: str, refs: Iterable[Value], spaces: dict[str, list[Value]]
) -> list[Value]:
    old, new = spaces[source], spaces[target]

    def moved(value: Value) -> Value:
        if not isinstance(value, Ref) or value.space != source:
            return value
        if not isinstance(old[value.at], Ref):
            size = 1 + old[value.at]
            new.extend(old[value.at : value.at + size])
            old[value.at] = Ref(target, len(new) - size)
        return old[value.at]

    done = len(new)
    result = [moved(value) for value in refs]
    while done < len(new):
        for i in range(done + 1, done + 1 + new[done]):
            new[i] = moved(new[i])
        done += 1 + new[done]
    return result


class Heap:
    def __init__(self, size: int) -> None:
        self.size = size
        self.spaces: dict[str, list[Value]] = {"young": [], "old": []}
        self.roots: list[Value] = []
        self.written: set[int] = set()
        self.copied = 0

    def new(self, fields: Iterable[Value]) -> Ref:
        fields = list(fields)
        if len(self.spaces["young"]) + 1 + len(fields) > self.size:
            fields = self._collect(fields)
        young = self.spaces["young"]
        ref = Ref("young", len(young))
        young.extend([len(fields), *fields])
        return ref

    def get(self, ref: Ref, i: int) -> Value:
        return self.spaces[ref.space][ref.at + 1 + i]

    def set(self, ref: Ref, i: int, value: Value) -> None:
        at = ref.at + 1 + i
        self.spaces[ref.space][at] = value
        if ref.space == "old" and isinstance(value, Ref) and value.space == "young":
            self.written.add(at)

    def minor(self) -> None:
        self._collect([])

    def _collect(self, extra: list[Value]) -> list[Value]:
        """does the work of minor. returns: the values in extra with their new places"""
        old = self.spaces["old"]
        before = len(old)
        fields = list(self.written)
        refs = [*self.roots, *extra, *(old[at] for at in fields)]
        refs = evacuate("young", "old", refs, self.spaces)
        for at, value in zip(reversed(fields), reversed(refs)):
            old[at] = value
        n = len(self.roots)
        self.roots = refs[:n]
        self.copied += len(old) - before
        self.spaces["young"] = []
        self.written.clear()
        return refs[n : n + len(extra)]

    def major(self) -> None:
        self.minor()
        spaces: dict[str, list[Value]] = {"old": self.spaces["old"], "next": []}
        roots = evacuate("old", "next", self.roots, spaces)

        def renamed(values: list[Value]) -> list[Value]:
            return [Ref("old", v.at) if isinstance(v, Ref) else v for v in values]

        self.roots, self.spaces["old"] = renamed(roots), renamed(spaces["next"])
        self.copied += len(spaces["next"])
