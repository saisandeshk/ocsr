def lr_groups(
    names: list[str], top: float, decay: float
) -> list[tuple[float, list[str]]]:
    """The learning rate and the names of each group,
    from the entrance (embed.) over the blocks to the rest."""
    ...
