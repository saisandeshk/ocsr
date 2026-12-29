from itertools import product

Gate = tuple[str, int, int]


def wires(gates: list[Gate], inputs: list[int]) -> list[int]:
    """The value of each wire: the inputs, and then one for each gate."""
    ...


def leaky(gates: list[Gate], secrets: int, randoms: int) -> list[int]:
    """The numbers of the wires whose chance to be 1 depends on the secrets.
    The inputs are two shares for each secret, and then the random bits."""
    ...


def masked_and() -> list[Gate]:
    """Gates for a0, a1, b0, b1, r on the wires 0 to 4. The last two wires are
    the shares of a AND b, and no wire is leaky."""
    ...
