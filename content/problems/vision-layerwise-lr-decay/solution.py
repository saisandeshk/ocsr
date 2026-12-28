def lr_groups(
    names: list[str], top: float, decay: float
) -> list[tuple[float, list[str]]]:
    """The learning rate and the names of each group,
    from the entrance (embed.) over the blocks to the rest."""
    blocks = [int(name.split(".")[1]) for name in names if name.startswith("blocks.")]
    last = max(blocks, default=-1) + 2
    groups: dict[int, list[str]] = {}
    for name in names:
        part = name.split(".")
        depth = (
            0
            if part[0] == "embed"
            else int(part[1]) + 1
            if part[0] == "blocks"
            else last
        )
        groups.setdefault(depth, []).append(name)
    return [(top * decay ** (last - depth), groups[depth]) for depth in sorted(groups)]
