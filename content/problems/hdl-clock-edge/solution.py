from collections.abc import Callable

State = dict[str, int]
Rules = dict[str, Callable[[State, State], int]]


def run(rules: Rules, start: State, inputs: list[State]) -> list[State]:
    """The values of all registers behind each tick of the clock.

    rules: register -> function of all registers before the tick and the inputs.
    """
    states = []
    now = dict(start)
    for wires in inputs:
        now = now | {name: rule(now, wires) for name, rule in rules.items()}
        states.append(now)
    return states


def button(ticks: int) -> tuple[Rules, State]:
    """The rules and the start of a circuit that turns a bouncing button into one pulse.

    Its input is "pin", its registers are s0, s1, count, level and pulse.
    """

    def last(r: State) -> bool:
        return r["s1"] != r["level"] and r["count"] == ticks - 1

    rules: Rules = {
        "s0": lambda r, wires: wires["pin"],
        "s1": lambda r, wires: r["s0"],
        "count": lambda r, wires: (
            0 if r["s1"] == r["level"] or last(r) else r["count"] + 1
        ),
        "level": lambda r, wires: r["s1"] if last(r) else r["level"],
        "pulse": lambda r, wires: int(last(r) and r["s1"] == 1),
    }
    return rules, dict.fromkeys(rules, 0)
