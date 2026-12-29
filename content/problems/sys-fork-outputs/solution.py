from functools import cache


def processes(program: list[tuple]) -> int:
    if not program or program[0][0] == "exit":
        return 1
    (kind, *args), *rest = program
    child = processes([*args[0], *rest]) if kind == "fork" else 0
    return child + processes(rest)


def outputs(program: list[tuple]) -> set[str]:
    def freeze(steps) -> tuple:
        return tuple((s[0], freeze(s[1])) if s[0] == "fork" else s for s in steps)

    def next_steps(state):
        """yields (printed, new state), where a process is (its parent, steps left)"""
        for me, (parent, steps) in enumerate(state):
            if not steps:
                continue
            (kind, *args), rest = steps[0], steps[1:]
            after = [*state]
            after[me] = (parent, rest if kind != "exit" else ())
            if kind == "fork":
                after.append((me, args[0] + rest))
            if kind == "wait":
                kids = [i for i, (p, _) in enumerate(state) if p == me]
                ended = [i for i in kids if not state[i][1]]
                if kids and not ended:
                    continue
                if ended:
                    after[ended[0]] = (None, ())
            yield args[0] if kind == "print" else "", tuple(after)

    @cache
    def endings(state) -> set[str]:
        steps = list(next_steps(state))
        return {text + end for text, new in steps for end in endings(new)} or {""}

    return set(endings(((None, freeze(program)),)))
