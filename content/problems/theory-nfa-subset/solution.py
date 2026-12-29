Moves = dict[tuple[int, str], set[int]]


def accepts(moves: Moves, start: int, final: set[int], word: str) -> bool:
    """Whether some way through the states that spells this word ends in a final one."""
    now = frozenset({start})
    for letter in word:
        now = step(moves, now, letter)
    return not now.isdisjoint(final)


def determinize(
    moves: Moves, start: int, letters: str
) -> dict[frozenset[int], dict[str, frozenset[int]]]:
    """The automaton whose states are sets of states.

    For each set that can be reached from {start}: letter → next set.
    """
    table = {}
    todo = [frozenset({start})]
    while todo:
        states = todo.pop()
        if states not in table:
            table[states] = {a: step(moves, states, a) for a in letters}
            todo.extend(table[states].values())
    return table


def step(moves: Moves, states: frozenset[int], letter: str) -> frozenset[int]:
    """Every state that this letter can lead to from one of these."""
    return frozenset().union(*(moves.get((q, letter), ()) for q in states))


# Ready to use:


def nth_from_end(n: int) -> tuple[Moves, int, set[int]]:
    """An NFA for "the letter at place n from the end is a 1": moves, start, final.

    State 0 waits, state i has seen the 1 and i - 1 letters after it.
    """
    moves = {(0, "0"): {0}, (0, "1"): {0, 1}}
    for i in range(1, n):
        moves[i, "0"] = moves[i, "1"] = {i + 1}
    return moves, 0, {n}
