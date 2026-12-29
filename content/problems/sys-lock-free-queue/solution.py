from collections.abc import Callable, Generator, Hashable, Sequence
from functools import cache

Memory = dict[Hashable, Hashable]
Program = Callable[[], Generator[tuple, Hashable, Hashable]]


def explore(
    memory: Memory, threads: Sequence[Program], limit: int = 60
) -> set[tuple[Hashable, ...]]:
    @cache
    def ahead(i: int, answers: tuple) -> tuple:
        """returns: the next request of a thread, or ("done", result)"""
        steps = threads[i]()
        try:
            request = next(steps)
            for answer in answers:
                request = steps.send(answer)
        except StopIteration as stop:
            return "done", stop.value
        if len(answers) >= limit:
            raise RuntimeError(f"thread {i} does not come to an end")
        return request

    outcomes, seen = set(), set()
    work = [(frozenset(memory.items()), ((),) * len(threads))]
    while work:
        situation = work.pop()
        if situation in seen:
            continue
        seen.add(situation)
        cells, answers = situation
        requests = [ahead(i, given) for i, given in enumerate(answers)]
        waiting = [i for i, request in enumerate(requests) if request[0] != "done"]
        if not waiting:
            outcomes.add(tuple(result for _, result in requests))
        for i in waiting:
            after = dict(cells)
            given = (*answers[i], perform(after, requests[i]))
            work.append(
                (frozenset(after.items()), (*answers[:i], given, *answers[i + 1 :]))
            )
    return outcomes


def enqueue(node: Hashable, value: Hashable) -> Generator[tuple, Hashable, None]:
    yield "write", (node, "value"), value
    yield "write", (node, "next"), None
    while True:
        tail = yield "read", "tail"
        behind = yield "read", (tail, "next")
        if behind is not None:
            yield "cas", "tail", tail, behind
        elif (yield "cas", (tail, "next"), None, node):
            yield "cas", "tail", tail, node
            return


def dequeue() -> Generator[tuple, Hashable, Hashable]:
    while True:
        head = yield "read", "head"
        tail = yield "read", "tail"
        first = yield "read", (head, "next")
        if first is None:
            return None
        if head == tail:
            yield "cas", "tail", tail, first
            continue
        value = yield "read", (first, "value")
        if (yield "cas", "head", head, first):
            return value


def empty_queue() -> Memory:
    return {"head": "start", "tail": "start", ("start", "next"): None}


def perform(memory: Memory, request: tuple) -> Hashable:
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
