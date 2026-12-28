def traffic_apart(ops: list[tuple[str, list[str]]], size: int) -> int:
    """The bytes that move to and from memory if every operation is a kernel of its own.

    ops: pairs of the result and the inputs, in the order in which they run.
    size: the bytes of a tensor.
    """
    ...


def traffic_fused(ops: list[tuple[str, list[str]]], keep: set[str], size: int) -> int:
    """The bytes that move if all operations are one kernel,
    which writes only the results in keep."""
    ...
