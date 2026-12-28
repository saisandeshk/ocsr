def broadcast_shapes(
    shape_a: tuple[int, ...], shape_b: tuple[int, ...]
) -> tuple[int, ...] | None:
    """The shape of a + b for arrays of these two shapes,
    or None when they do not fit together."""
    ...
