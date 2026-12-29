import itertools
import random

from _load import load_solution

mod = load_solution(__file__)
run, button = mod.run, mod.button


def press(ticks, pins):
    """All states of the button circuit for these values of the pin."""
    return run(*button(ticks), [{"pin": p} for p in pins])


def row(states, name):
    return [s[name] for s in states]


def by_hand(ticks, pins):
    """Level and pulse from the pins: s1 before tick t is the pin of tick t - 2."""
    seen, level, levels, pulses = [0, 0, *pins], 0, [], []
    since = 0  # the first tick that may count for the next change
    for t in range(len(pins)):
        window = seen[max(since, t - ticks + 1) : t + 1]
        change = len(window) == ticks and all(x != level for x in window)
        if change:
            level, since = 1 - level, t + 1
        levels.append(level)
        pulses.append(int(change and level == 1))
    return levels, pulses


def test_a_counter_counts_the_ticks():
    rules = {"n": lambda r, wires: (r["n"] + wires["up"]) % 4}
    states = run(rules, {"n": 2}, [{"up": 1}, {"up": 0}, {"up": 1}, {"up": 1}])
    assert states == [{"n": 3}, {"n": 3}, {"n": 0}, {"n": 1}]


def test_two_registers_swap_their_values():
    rules = {"a": lambda r, wires: r["b"], "b": lambda r, wires: r["a"]}
    states = run(rules, {"a": 1, "b": 2}, [{}, {}, {}])
    assert states == [{"a": 2, "b": 1}, {"a": 1, "b": 2}, {"a": 2, "b": 1}]


def test_the_order_of_the_rules_means_nothing():
    rules = {
        "x": lambda r, wires: wires["d"],
        "y": lambda r, wires: r["x"],
        "z": lambda r, wires: r["y"] ^ r["x"],
    }
    inputs = [{"d": d} for d in (1, 0, 1, 1, 0, 0)]
    want = run(rules, {"x": 0, "y": 0, "z": 0}, inputs)
    assert row(want, "z") == [0, 1, 1, 1, 0, 1]
    for names in itertools.permutations(rules):
        mixed = {name: rules[name] for name in names}
        assert run(mixed, {"x": 0, "y": 0, "z": 0}, inputs) == want


def test_a_register_without_a_rule_keeps_its_value():
    rules = {"n": lambda r, wires: r["n"] + r["step"]}
    states = run(rules, {"n": 0, "step": 3}, [{}, {}])
    assert states == [{"n": 3, "step": 3}, {"n": 6, "step": 3}]


def test_no_ticks_and_the_start_stays_as_it_was():
    start = {"n": 5}
    assert run({"n": lambda r, wires: 0}, start, []) == []
    run({"n": lambda r, wires: 0}, start, [{}, {}])
    assert start == {"n": 5}


def test_the_pin_passes_two_registers_first():
    states = press(3, [1, 0, 1, 1, 0])
    assert row(states, "s0") == [1, 0, 1, 1, 0]
    assert row(states, "s1") == [0, 1, 0, 1, 1]
    assert set(states[0]) == {"s0", "s1", "count", "level", "pulse"}


def test_a_steady_press_counts_after_enough_ticks():
    states = press(3, [1] * 7)
    assert row(states, "count") == [0, 0, 1, 2, 0, 0, 0]
    assert row(states, "level") == [0, 0, 0, 0, 1, 1, 1]
    assert row(states, "pulse") == [0, 0, 0, 0, 1, 0, 0]


def test_one_tick_back_starts_the_count_anew():
    states = press(3, [1, 1, 0, 1, 1, 1, 1, 1])
    assert row(states, "count") == [0, 0, 1, 2, 0, 1, 2, 0]
    assert row(states, "level") == [0] * 7 + [1]


def test_letting_go_gives_no_pulse():
    states = press(2, [1] * 6 + [0] * 6)
    assert row(states, "level") == [0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0]
    assert sum(row(states, "pulse")) == 1


def test_a_single_tick_can_be_enough():
    states = press(1, [1, 0, 1, 1])
    assert row(states, "level") == [0, 0, 1, 0]
    assert row(states, "pulse") == [0, 0, 1, 0]


def test_random_bouncing_agrees_with_a_look_at_the_pins():
    rng = random.Random(0)
    for ticks in (1, 2, 3, 5):
        pins = [p for _ in range(60) for p in [rng.getrandbits(1)] * rng.randint(1, 9)]
        states = press(ticks, pins)
        assert (row(states, "level"), row(states, "pulse")) == by_hand(ticks, pins)
