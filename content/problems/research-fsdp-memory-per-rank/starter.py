def memory_through_step(
    units: list[int], activations: list[int], world: int
) -> list[int]:
    """The bytes in the memory of a GPU while each unit is computed: forward,
    then backward.

    units: the weights of each unit.
    activations: the bytes that its forward pass leaves. world: the number of GPUs.
    """
    ...
