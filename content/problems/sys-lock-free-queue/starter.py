from collections.abc import Callable, Generator, Hashable, Sequence

Memory = dict[Hashable, Hashable]
Program = Callable[[], Generator[tuple, Hashable, Hashable]]


def explore(
    memory: Memory, threads: Sequence[Program], limit: int = 60
) -> set[tuple[Hashable, ...]]:
    """returns: all tuples of results that some order of the requests leads to"""
    ...


def enqueue(node: Hashable, value: Hashable) -> Generator[tuple, Hashable, None]:
    """puts value at the end of the queue, in the new node with this name"""
    ...


def dequeue() -> Generator[tuple, Hashable, Hashable]:
    """returns: the first value, which leaves the queue, or None if there is none"""
    ...


# Ready to use:


def empty_queue() -> Memory:
    return {"head": "start", "tail": "start", ("start", "next"): None}


def perform(memory: Memory, request: tuple) -> Hashable:
    """carries out one request, and changes the memory. returns: the answer"""
    match request:
        case "read", place:
            return memory[place]
        case "write", place, value:
            memory[place] = value
            return None
        case "cas", place, old, new:
            if memory[place] != old:
                return False
            memory[place] = new
            return True
    raise ValueError(f"no such request: {request}")
