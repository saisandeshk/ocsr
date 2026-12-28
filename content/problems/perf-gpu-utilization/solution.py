def blocks_at_once(
    chip: dict[str, int], threads: int, registers: int, shared: int
) -> int:
    """How many blocks run on one processor of the chip at the same time.

    A block has `threads` threads with `registers` registers each,
    and `shared` bytes of shared memory.
    """
    room = [chip["blocks"], chip["threads"] // threads]
    if registers:
        room.append(chip["registers"] // (threads * registers))
    if shared:
        room.append(chip["shared"] // shared)
    return min(room)


def registers_left(
    chip: dict[str, int], threads: int, registers: int, shared: int
) -> int:
    """The most registers for each thread with which as many blocks run as now,
    and no block less."""
    return chip["registers"] // (
        threads * blocks_at_once(chip, threads, registers, shared)
    )


# Ready to use:

H100 = {"blocks": 32, "threads": 2048, "registers": 65_536, "shared": 233_472}
