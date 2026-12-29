from itertools import combinations

Thread = list[tuple]


def replaced(items: tuple, i: int, item) -> tuple:
    return (*items[:i], item, *items[i + 1 :])


def written(memory: tuple, name: str, value: int) -> tuple:
    return tuple(sorted({**dict(memory), name: value}.items()))


def outcomes(threads: list[Thread], buffers: bool = True) -> set[tuple[int, ...]]:
    empty = tuple(() for _ in threads)
    start = (tuple(0 for _ in threads), empty, (), empty)
    seen, work, results = {start}, [start], set()
    while work:
        done, waiting, memory, loaded = work.pop()
        if all(k == len(thread) for k, thread in zip(done, threads)):
            results.add(sum(loaded, ()))
        after = []
        for t, thread in enumerate(threads):
            if waiting[t]:
                first, *rest = waiting[t]
                moved = replaced(waiting, t, tuple(rest))
                after.append((done, moved, written(memory, *first), loaded))
            if done[t] == len(thread):
                continue
            kind, *args = thread[done[t]]
            ahead = replaced(done, t, done[t] + 1)
            if kind == "store" and buffers:
                longer = replaced(waiting, t, (*waiting[t], tuple(args)))
                after.append((ahead, longer, memory, loaded))
            elif kind == "store":
                after.append((ahead, waiting, written(memory, *args), loaded))
            elif kind == "load":
                value = dict([*memory, *waiting[t]]).get(args[0], 0)
                more = replaced(loaded, t, (*loaded[t], value))
                after.append((ahead, waiting, memory, more))
            elif not waiting[t]:
                after.append((ahead, waiting, memory, loaded))
        new = set(after) - seen
        seen |= new
        work.extend(new)
    return results


def repair(threads: list[Thread]) -> list[tuple[int, int]]:
    wanted = outcomes(threads, buffers=False)
    places = [(t, k) for t, thread in enumerate(threads) for k in range(1, len(thread))]
    for count in range(len(places) + 1):
        for chosen in combinations(places, count):
            fenced = [list(thread) for thread in threads]
            for t, k in reversed(chosen):
                fenced[t].insert(k, ("fence",))
            if outcomes(fenced) == wanted:
                return list(chosen)
    raise AssertionError("fences everywhere are always enough")
