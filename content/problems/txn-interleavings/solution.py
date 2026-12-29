from collections.abc import Callable

Step = Callable[[dict, dict], bool | None]


def explore(shared: dict, programs: list[list[Step]]) -> tuple[dict, dict]:
    """All states in which everybody is done, and all in which nobody can go on,
    each with a schedule that leads there."""
    ends, stuck, seen = {}, {}, set()
    todo = [(_freeze(shared), ((),) * len(programs), (0,) * len(programs), ())]
    while todo:
        world, memories, places, way = todo.pop()
        if (world, memories, places) in seen:
            continue
        seen.add((world, memories, places))
        waiting = True
        for i, program in enumerate(programs):
            if places[i] == len(program):
                continue
            new, own = dict(world), dict(memories[i])
            if program[places[i]](new, own) is False:
                continue
            waiting = False
            later = memories[:i] + (_freeze(own),) + memories[i + 1 :]
            further = places[:i] + (places[i] + 1,) + places[i + 1 :]
            todo.append((_freeze(new), later, further, way + (i,)))
        if waiting:
            done = all(p == len(program) for p, program in zip(places, programs))
            (ends if done else stuck).setdefault(world, way)
    return ends, stuck


def _freeze(state):
    """A dictionary as a tuple, which can be put into a set."""
    return tuple(sorted(state.items()))
