Layer = tuple[float, float]
Chip = tuple[float, float]


def product(m: int, k: int, n: int, itemsize: int) -> Layer:
    """The operations and bytes of a matrix product (m, k) @ (k, n)."""
    return 2 * m * k * n, (m * k + k * n + m * n) * itemsize


def elementwise(size: int, inputs: int, itemsize: int) -> Layer:
    """The operations and bytes of a function that joins `inputs` arrays with `size`
    numbers into one."""
    return size, (inputs + 1) * size * itemsize


def seconds(layers: list[Layer], chip: Chip) -> float:
    """The time for all layers, one after the other,
    on a chip (operations per second, bytes per second)."""
    peak, bandwidth = chip
    return sum(
        max(operations / peak, moved / bandwidth) for operations, moved in layers
    )


def best_buy(
    layers: list[Layer], chip: Chip, offers: dict[str, Chip]
) -> tuple[str, float]:
    """The name of the offer on which the layers take the least time,
    and how many times as fast it is."""
    name = min(offers, key=lambda name: seconds(layers, offers[name]))
    return name, seconds(layers, chip) / seconds(layers, offers[name])
