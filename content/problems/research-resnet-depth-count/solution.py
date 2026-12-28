def convolutions(
    blocks: tuple[int, int, int, int], bottleneck: bool
) -> list[tuple[int, int, int]]:
    """All convolutions as (k, c_in, c_out), in the order of the network.

    blocks: how many each stage has.
    """
    plan, c = [(7, 3, 64)], 64
    for number, w in zip(blocks, (64, 128, 256, 512)):
        for _ in range(number):
            out = 4 * w if bottleneck else w
            plan += (
                [(1, c, w), (3, w, w), (1, w, out)]
                if bottleneck
                else [(3, c, w), (3, w, w)]
            )
            if c != out:
                plan.append((1, c, out))
            c = out
    return plan


def depth(blocks: tuple[int, int, int, int], bottleneck: bool) -> int:
    """The number of layers with weights, without those of the shortcuts."""
    return 2 + (3 if bottleneck else 2) * sum(blocks)


def weights(
    blocks: tuple[int, int, int, int], bottleneck: bool, classes: int = 1000
) -> int:
    """The number of all learned numbers, with those of the batch norms
    and the linear layer."""
    plan = convolutions(blocks, bottleneck)
    return sum(k * k * a * b + 2 * b for k, a, b in plan) + (plan[-1][2] + 1) * classes
