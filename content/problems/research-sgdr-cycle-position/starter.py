import math


def sgdr_position(t: int, T0: int, Tmult: int) -> tuple[int, int]:
    """How many steps ago the current cycle began, and how long it is."""
    ...


def restart_lr(t: int, T0: int, Tmult: int, lr_max: float, lr_min: float = 0.0) -> float:
    """The learning rate at step t: a cosine from lr_max to lr_min in each cycle."""
    ...


def steps_to_run(budget: int, T0: int, Tmult: int) -> int:
    """The largest number of steps within the budget that ends with a full cycle."""
    ...
