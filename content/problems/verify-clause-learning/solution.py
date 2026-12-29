from collections import defaultdict

from _load import load_solution

Clause = tuple[int, ...]


def implied(clauses: list[Clause], clause: Clause) -> bool:
    return propagate(clauses, {abs(x): x < 0 for x in clause}) is None


def is_proof(clauses: list[Clause], proof: list[Clause]) -> bool:
    known = list(clauses)
    for clause in proof:
        if not implied(known, clause):
            return False
        known.append(clause)
    return bool(proof) and len(proof[-1]) == 0


class Search:
    """The literals that are true now, with the level and the reason of each."""

    def __init__(self, clauses: list[Clause]) -> None:
        self.containing: dict[int, list[Clause]] = defaultdict(list)
        self.trail: list[int] = []
        self.true: set[int] = set()
        self.level: dict[int, int] = {}
        self.reason: dict[int, Clause | None] = {}
        self.weight: dict[int, float] = {}
        self.bonus = 1.0
        self.now = 0
        for clause in clauses:
            self.add(clause)

    def add(self, clause: Clause) -> None:
        for x in clause:
            self.containing[x].append(clause)
            self.weight.setdefault(abs(x), 0.0)

    def assign(self, x: int, reason: Clause | None) -> None:
        self.trail.append(x)
        self.true.add(x)
        self.level[abs(x)], self.reason[abs(x)] = self.now, reason

    def conclude(self, start: int) -> Clause | None:
        """draws conclusions from the trail. returns: a clause that is false, or None"""
        while start < len(self.trail):
            for clause in self.containing[-self.trail[start]]:
                if any(x in self.true for x in clause):
                    continue
                left = [x for x in clause if -x not in self.true]
                if not left:
                    return clause
                if len(left) == 1:
                    self.assign(left[0], clause)
            start += 1
        return None

    def analyze(self, clause: Clause) -> Clause:
        """returns: the clause to learn, with the literal of this level in front"""
        seen: set[int] = set()
        earlier: list[int] = []
        here, i = 0, len(self.trail)
        while True:
            for v in {abs(x) for x in clause} - seen:
                if self.level[v] > 0:
                    seen.add(v)
                    self.weight[v] += self.bonus
                    if self.level[v] == self.now:
                        here += 1
                    else:
                        earlier.append(-v if v in self.true else v)
            i -= 1
            while abs(self.trail[i]) not in seen:
                i -= 1
            here -= 1
            if here == 0:
                self.bonus *= 1.05
                return (-self.trail[i], *earlier)
            clause = self.reason[abs(self.trail[i])]

    def go_back(self, level: int) -> None:
        while self.trail and self.level[abs(self.trail[-1])] > level:
            self.true.remove(self.trail.pop())
        self.now = level


def solve(clauses: list[Clause]) -> tuple[str, dict[int, bool] | list[Clause]]:
    search, proof = Search(clauses), []
    for clause in clauses:
        if not clause or (len(clause) == 1 and -clause[0] in search.true):
            return "unsat", [()]
        if len(clause) == 1 and clause[0] not in search.true:
            search.assign(clause[0], clause)
    start = 0
    while True:
        conflict = search.conclude(start)
        if conflict and search.now == 0:
            return "unsat", [*proof, ()]
        if conflict:
            learned = search.analyze(conflict)
            proof.append(learned)
            search.add(learned)
            search.go_back(max((search.level[abs(x)] for x in learned[1:]), default=0))
            start = len(search.trail)
            search.assign(learned[0], learned)
        else:
            free = [v for v in search.weight if not {v, -v} & search.true]
            if not free:
                return "sat", {abs(x): x > 0 for x in search.trail}
            start = len(search.trail)
            search.now += 1
            search.assign(-max(free, key=search.weight.get), None)


def propagate(
    clauses: list[Clause], known: dict[int, bool]
) -> tuple[list[Clause], dict[int, bool]] | None:
    return load_solution("verify-dpll").propagate(clauses, known)
