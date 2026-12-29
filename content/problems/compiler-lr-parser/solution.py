from collections import deque
from typing import NamedTuple

Grammar = dict[str, list[tuple[str, ...]]]
END = "$"


class WrongWord(Exception):
    """args: the place of the word, and all words that would have been right there"""


class State(NamedTuple):
    actions: dict[str, set[tuple]]
    goto: dict[str, int]


def first(grammar: Grammar) -> dict[str, set[str]]:
    found = {name: set() for name in grammar}
    size = -1
    while size != (size := sum(map(len, found.values()))):
        for name, bodies in grammar.items():
            for body in bodies:
                found[name] |= beginnings(found, body)
    return found


def beginnings(firsts: dict[str, set[str]], symbols: tuple[str, ...]) -> set[str]:
    """returns: the words that a text of these symbols can begin with"""
    found = set()
    for symbol in symbols:
        words = firsts.get(symbol, {symbol})
        found |= words - {""}
        if "" not in words:
            return found
    return found | {""}


def build(grammar: Grammar, start: str) -> list[State]:
    firsts = first(grammar)

    def closure(items: set[tuple]) -> frozenset[tuple]:
        """An item is (name, body, how much of the body is there, next word)."""
        found, work = set(items), list(items)
        while work:
            _, body, dot, after = work.pop()
            if dot == len(body) or body[dot] not in grammar:
                continue
            for word in beginnings(firsts, (*body[dot + 1 :], after)):
                for rule in grammar[body[dot]]:
                    item = (body[dot], rule, 0, word)
                    if item not in found:
                        found.add(item)
                        work.append(item)
        return frozenset(found)

    def number(items: set[tuple]) -> int:
        items = closure(items)
        if items not in numbers:
            numbers[items] = len(numbers)
            work.append(items)
        return numbers[items]

    numbers, work, table = {}, deque(), []
    number({("", (start,), 0, END)})
    while work:
        state, onward = State({}, {}), {}
        for name, body, dot, after in work.popleft():
            if dot < len(body):
                onward.setdefault(body[dot], set()).add((name, body, dot + 1, after))
            else:
                action = ("reduce", name, body) if name else ("accept",)
                state.actions.setdefault(after, set()).add(action)
        for symbol, items in onward.items():
            if symbol in grammar:
                state.goto[symbol] = number(items)
            else:
                action = "shift", number(items)
                state.actions.setdefault(symbol, set()).add(action)
        table.append(state)
    return table


def parse(table: list[State], words: list[str]) -> tuple:
    states, trees = [0], []
    for i, word in enumerate([*words, END]):
        while True:
            actions = table[states[-1]].actions
            if word not in actions:
                raise WrongWord(i, sorted(actions))
            kind, *rest = max(actions[word], key=lambda action: action[0])
            if kind == "accept":
                return trees[0]
            if kind == "shift":
                states.append(rest[0])
                trees.append(word)
                break
            name, body = rest
            keep = len(trees) - len(body)
            trees[keep:] = [(name, *trees[keep:])]
            del states[keep + 1 :]
            states.append(table[states[-1]].goto[name])


def conflict(table: list[State]) -> tuple[list[str], str] | None:
    seen, work = {0}, deque([(0, [])])
    while work:
        number, symbols = work.popleft()
        actions, onward = table[number].actions, dict(table[number].goto)
        for word in sorted(actions):
            if len(actions[word]) > 1:
                return symbols, word
            for kind, *rest in actions[word]:
                if kind == "shift":
                    onward[word] = rest[0]
        for symbol in sorted(onward):
            if onward[symbol] not in seen:
                seen.add(onward[symbol])
                work.append((onward[symbol], [*symbols, symbol]))
    return None
