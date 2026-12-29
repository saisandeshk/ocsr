Gates = dict[str, tuple[str, ...]]


def settle(gates: Gates, inputs: dict[str, int]) -> dict[str, int]:
    """The value of every wire, inputs included, once nothing changes any more.

    gates: the wire that a gate drives -> (kind, first input, ...).
    """
    ...


def critical_path(gates: Gates, delays: dict[str, int]) -> tuple[int, list[str]]:
    """When the last wire is right, and the wires on the way that take so long,
    from an input to that last wire."""
    ...


# Ready to use:


def ripple_adder(bits: int) -> Gates:
    """A net list that adds a0, a1, ... and b0, b1, ... to s0, s1, ...
    The carry goes from c0 = 0 through c1, c2, ... to the last one."""
    gates: Gates = {}
    for i in range(bits):
        gates |= {
            f"s{i}": ("xor", f"half{i}", f"c{i}"),
            f"c{i + 1}": ("or", f"both{i}", f"pass{i}"),
            f"pass{i}": ("and", f"half{i}", f"c{i}"),
            f"both{i}": ("and", f"a{i}", f"b{i}"),
            f"half{i}": ("xor", f"a{i}", f"b{i}"),
        }
    return gates
