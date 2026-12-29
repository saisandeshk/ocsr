class Store:
    """Values with versions on n nodes, without a leader."""

    def __init__(self, nodes: list["Node"], w: int, r: int):
        self.nodes, self.w, self.r = nodes, w, r
        self.notes: dict[tuple[int, str], tuple[int, object]] = {}

    def put(self, key: str, version: int, value: object) -> None:
        """Writes to all nodes, and raises Unavailable if fewer than w have it."""
        taken = 0
        for i, node in enumerate(self.nodes):
            try:
                node.put(key, version, value)
                taken += 1
            except Down:
                if version > self.notes.get((i, key), (0, None))[0]:
                    self.notes[i, key] = version, value
        if taken < self.w:
            raise Unavailable

    def get(self, key: str) -> tuple[int, object]:
        """The newest of r answers as (version, value). Repairs those that are older."""
        answers = []
        for node in self.nodes:
            if len(answers) == self.r:
                break
            try:
                answers.append((node, node.get(key)))
            except Down:
                continue
        if len(answers) < self.r:
            raise Unavailable
        newest = max((pair for _, pair in answers), key=lambda pair: pair[0])
        for node, pair in answers:
            if pair[0] < newest[0]:
                try:
                    node.put(key, *newest)
                except Down:
                    continue
        return newest

    def deliver(self) -> None:
        """Tries to deliver the writes that did not reach their node."""
        for (i, key), pair in list(self.notes.items()):
            try:
                self.nodes[i].put(key, *pair)
                del self.notes[i, key]
            except Down:
                continue


# Ready to use:


class Down(Exception):
    """The node cannot be reached."""


class Unavailable(Exception):
    """Too few nodes have answered."""


class Node:
    """One copy. It keeps the largest version of each key."""

    def __init__(self):
        self.up = True
        self._pairs = {}

    def get(self, key: str) -> tuple[int, object]:
        if not self.up:
            raise Down
        return self._pairs.get(key, (0, None))

    def put(self, key: str, version: int, value: object) -> None:
        if version > self.get(key)[0]:
            self._pairs[key] = version, value
