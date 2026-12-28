def traffic_apart(ops: list[tuple[str, list[str]]], size: int) -> int:
    """The bytes that move to and from memory if every operation is a kernel of its own.

    ops: pairs of the result and the inputs, in the order in which they run.
    size: the bytes of a tensor.
    """
    return sum(len(set(inputs)) + 1 for _, inputs in ops) * size


def traffic_fused(ops: list[tuple[str, list[str]]], keep: set[str], size: int) -> int:
    """The bytes that move if all operations are one kernel,
    which writes only the results in keep."""
    made = {result for result, _ in ops}
    read = {name for _, inputs in ops for name in inputs}
    return (len(read - made) + len(keep)) * size
