def update_moments(
    m: float, v: float, grad: float, beta1: float = 0.9, beta2: float = 0.999
) -> tuple[float, float]:
    """The running averages of the gradient and of its square, after one more gradient.

    Numbers or arrays.
    """
    ...


def bias_correct(moment: float, beta: float, t: int) -> float:
    """The average after step t (1 for the first),
    without the influence of the 0 that it started from."""
    ...
