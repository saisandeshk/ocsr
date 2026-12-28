Layer = tuple[float, float]
Chip = tuple[float, float]


def product(m: int, k: int, n: int, itemsize: int) -> Layer:
    """The operations and bytes of a matrix product (m, k) @ (k, n)."""
    ...


def elementwise(size: int, inputs: int, itemsize: int) -> Layer:
    """The operations and bytes of a function that joins `inputs` arrays with `size`
    numbers into one."""
    ...


def seconds(layers: list[Layer], chip: Chip) -> float:
    """The time for all layers, one after the other,
    on a chip (operations per second, bytes per second)."""
    ...


def best_buy(
    layers: list[Layer], chip: Chip, offers: dict[str, Chip]
) -> tuple[str, float]:
    """The name of the offer on which the layers take the least time,
    and how many times as fast it is."""
    ...
