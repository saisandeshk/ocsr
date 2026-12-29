from collections.abc import Callable


State = dict[str, int]
Rules = dict[str, Callable[[State, State], int]]


def run(rules: Rules, start: State, inputs: list[State]) -> list[State]:
    """The values of all registers behind each tick of the clock.

    rules: register -> function of all registers before the tick and the inputs.
    """
    ...


def button(ticks: int) -> tuple[Rules, State]:
    """The rules and the start of a circuit that turns a bouncing button into one pulse.

    Its input is "pin", its registers are s0, s1, count, level and pulse.
    """
    ...
