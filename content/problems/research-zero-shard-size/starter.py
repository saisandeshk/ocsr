def shard_size(total: int, N: int) -> int:
    """How many numbers each of N equal shards has, rounded up."""
    ...


def peak_gradient(layers: list[int], N: int) -> int:
    """The most gradient values that a GPU holds at any moment of the backward pass.

    layers: the number of weights of each layer, in the order of the model.
    N: the number of GPUs.
    """
    ...
