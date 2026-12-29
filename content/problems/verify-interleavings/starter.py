from collections.abc import Callable, Iterator

Memory = dict[str, int]
Step = Callable[[Memory], Memory | None]
Places = tuple[int, ...]


def reachable(
    threads: list[list[Step]], memory: Memory
) -> Iterator[tuple[Places, Memory, tuple[int, ...]]]:
    """Every situation that some order of the steps leads to, once each: how far each
    thread is, the memory, and the shortest way there. The shortest ways come first."""
    ...


def find(
    threads: list[list[Step]],
    memory: Memory,
    bad: Callable[[Places, Memory], bool],
) -> tuple[str, tuple[int, ...]] | None:
    """The shortest way to a situation that is "bad" or "stuck", or None."""
    ...
