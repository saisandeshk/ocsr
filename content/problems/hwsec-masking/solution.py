from itertools import product

Gate = tuple[str, int, int]


def wires(gates: list[Gate], inputs: list[int]) -> list[int]:
    """The value of each wire: the inputs, and then one for each gate."""
    values = list(inputs)
    for kind, i, j in gates:
        x, y = values[i], values[j]
        values.append(x ^ y if kind == "xor" else x & y)
    return values


def leaky(gates: list[Gate], secrets: int, randoms: int) -> list[int]:
    """The numbers of the wires whose chance to be 1 depends on the secrets.
    The inputs are two shares for each secret, and then the random bits."""
    counts = []  # for each value of the secrets: how often each wire is 1
    for secret in product((0, 1), repeat=secrets):
        runs = []
        for coins in product((0, 1), repeat=secrets + randoms):
            pairs = zip(secret, coins)
            shares = [share for s, coin in pairs for share in (s ^ coin, coin)]
            runs.append(wires(gates, shares + list(coins[secrets:])))
        counts.append([sum(wire) for wire in zip(*runs)])
    return [i for i, seen in enumerate(zip(*counts)) if len(set(seen)) > 1]


def masked_and() -> list[Gate]:
    """Gates for a0, a1, b0, b1, r on the wires 0 to 4. The last two wires are
    the shares of a AND b, and no wire is leaky."""
    a0, a1, b0, b1, r = range(5)
    return [
        ("and", a0, b1),  # 5
        ("and", a1, b0),  # 6
        ("and", a1, b1),  # 7
        ("and", a0, b0),  # 8
        ("xor", r, 5),  # 9: from here on, every sum has r in it
        ("xor", 9, 6),  # 10
        ("xor", 10, 7),  # 11
        ("xor", r, 8),  # 12
    ]
