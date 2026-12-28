from itertools import accumulate


def memory_through_step(
    units: list[int], activations: list[int], world: int
) -> list[int]:
    """The bytes in the memory of a GPU while each unit is computed: forward,
    then backward.

    units: the weights of each unit.
    activations: the bytes that its forward pass leaves. world: the number of GPUs.
    """
    state = sum(16 * ((n + world - 1) // world) for n in units)
    kept = list(accumulate(activations))  # by the units up to each one
    forward = [state + 2 * n + a for n, a in zip(units, kept)]
    backward = [state + 4 * n + a for n, a in zip(units, kept)]
    return forward + backward[::-1]
