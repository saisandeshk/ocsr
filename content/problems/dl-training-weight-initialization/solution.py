import numpy as np


def xavier_normal_std(fan_in: int, fan_out: int) -> float:
    """The standard deviation of a normal draw with variance 2 / (fan_in + fan_out)."""
    return np.sqrt(2 / (fan_in + fan_out))


def xavier_uniform_bound(fan_in: int, fan_out: int) -> float:
    """The limit a for which a uniform draw from [-a, a] has variance
    2 / (fan_in + fan_out)."""
    return np.sqrt(3) * xavier_normal_std(
        fan_in, fan_out
    )  # the variance of the draw is a^2 / 3


def kaiming_normal_std(fan_in: int, gain: float = np.sqrt(2)) -> float:
    """The standard deviation of a normal draw with variance gain^2 / fan_in."""
    return gain / np.sqrt(fan_in)


def kaiming_uniform_bound(fan_in: int, gain: float = np.sqrt(2)) -> float:
    """The limit a for which a uniform draw from [-a, a] has variance
    gain^2 / fan_in."""
    return np.sqrt(3) * kaiming_normal_std(fan_in, gain)
