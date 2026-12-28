def convolutions(
    blocks: tuple[int, int, int, int], bottleneck: bool
) -> list[tuple[int, int, int]]:
    """All convolutions as (k, c_in, c_out), in the order of the network.

    blocks: how many each stage has.
    """
    ...


def depth(blocks: tuple[int, int, int, int], bottleneck: bool) -> int:
    """The number of layers with weights, without those of the shortcuts."""
    ...


def weights(
    blocks: tuple[int, int, int, int], bottleneck: bool, classes: int = 1000
) -> int:
    """The number of all learned numbers, with those of the batch norms
    and the linear layer."""
    ...
