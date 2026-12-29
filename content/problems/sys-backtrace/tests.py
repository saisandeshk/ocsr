import random

from _load import load_solution

mod = load_solution(__file__)
where, backtrace = mod.where, mod.backtrace

SYMBOLS = {"main": 0x1200, "add": 0x1100, "count": 0x1140}


def stack(*frames, first=0x7F00):
    """A memory in which these (address, return address) are linked, ending with 0."""
    memory = {}
    for (at, back), above in zip(frames, [*(f[0] for f in frames[1:]), 0]):
        memory |= {at: above, at + 8: back}
    return memory


def test_the_function_of_an_address():
    assert where(0x1100, SYMBOLS) == ("add", 0) and where(0x113F, SYMBOLS) == (
        "add",
        63,
    )
    assert where(0x1140, SYMBOLS) == ("count", 0) and where(0x1300, SYMBOLS) == (
        "main",
        256,
    )
    assert where(0x10FF, SYMBOLS) == ("?", 0x10FF)


def test_three_functions_inside_each_other():
    memory = stack((0x7F00, 0x1161), (0x7F30, 0x1234), (0x7F60, 0x9999))
    want = [("add", 10), ("count", 0x21), ("main", 0x34)]
    assert backtrace(memory, 0x110A, 0x7F00, SYMBOLS) == want


def test_a_crash_in_main_itself():
    memory = {0x7F60: 0, 0x7F68: 0x9999}
    assert backtrace(memory, 0x1204, 0x7F60, SYMBOLS) == [("main", 4)]


def test_a_function_that_calls_itself_shows_each_time():
    frames = [(0x7000 + 32 * i, 0x1155) for i in range(5)]
    memory = stack(*frames, (0x7100, 0x1210), (0x7140, 0x1))
    names = [name for name, _ in backtrace(memory, 0x1142, 0x7000, SYMBOLS)]
    assert names == ["count"] * 6 + ["main"]


def test_a_call_at_the_very_end_of_a_function():
    # add ends with a call of exit, so the return address is the start of count.
    symbols = SYMBOLS | {"exit": 0x2000}
    memory = stack((0x7F00, 0x1140), (0x7F30, 0x1220), (0x7F60, 0x1))
    want = [("exit", 6), ("add", 0x40), ("main", 0x20)]
    assert backtrace(memory, 0x2006, 0x7F00, symbols) == want
    # The place of the crash itself is taken as it is.
    assert backtrace({0x7F00: 0}, 0x1140, 0x7F00, symbols) == [("count", 0)]


def test_a_saved_frame_that_was_written_over():
    memory = stack((0x7F00, 0x1161), (0x7F30, 0x1234), (0x7F60, 0x9999))
    memory[0x7F30] = 0x4141414141414141
    want = [("add", 0), ("count", 0x21), ("main", 0x34)]
    assert backtrace(memory, 0x1100, 0x7F00, SYMBOLS) == want
    memory[0x7F00] = 0x4141414141414141
    assert backtrace(memory, 0x1100, 0x7F00, SYMBOLS) == want[:2]


def test_a_list_that_leads_in_a_circle_ends():
    memory = {0x7F00: 0x7F30, 0x7F08: 0x1161, 0x7F30: 0x7F00, 0x7F38: 0x1234}
    want = [("add", 1), ("count", 0x21), ("main", 0x34)]
    assert backtrace(memory, 0x1101, 0x7F00, SYMBOLS) == want
    assert backtrace({80: 80, 88: 0x1234}, 0x1101, 80, SYMBOLS) == [want[0], want[2]]


def test_memory_that_is_not_there():
    assert backtrace({}, 0x1150, 0x7F00, SYMBOLS) == [("count", 16)]
    assert backtrace({0x7F00: 0x7F30}, 0x1150, 0x7F00, SYMBOLS) == [("count", 16)]


def test_a_return_address_outside_of_all_functions():
    memory = stack((0x7F00, 0x99), (0x7F30, 0x1))
    assert backtrace(memory, 0x1100, 0x7F00, SYMBOLS) == [("add", 0), ("?", 0x99)]


def test_random_chains_of_calls():
    rng = random.Random(0)
    starts = sorted(rng.sample(range(0x1000, 0x9000), 40))
    symbols = {f"f{i}": s for i, s in enumerate(starts)}
    for _ in range(50):
        chain = [rng.randrange(39) for _ in range(rng.randint(1, 12))]
        places = [(i, rng.randint(1, starts[i + 1] - starts[i])) for i in chain]
        at, frames = 0x70000, []
        for i, behind in places[1:]:
            frames.append((at, starts[i] + behind))
            at += 16 * rng.randint(1, 9)
        memory = stack(*frames, (at, 0x1))
        i, behind = places[0]
        rip = starts[i] + behind - 1
        want = [(f"f{i}", behind - 1), *((f"f{i}", b) for i, b in places[1:])]
        shuffled = dict(rng.sample(list(symbols.items()), 40))
        assert backtrace(memory, rip, 0x70000, shuffled) == want
