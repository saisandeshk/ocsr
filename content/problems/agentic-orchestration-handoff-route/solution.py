from collections.abc import Callable

Agent = Callable[[str, list[tuple[str, str]]], tuple]


def run(
    agents: dict[str, Agent], start: str, task: str, most: int
) -> tuple[str, str, list[str]]:
    """How the case ended ("answer", "circle" or "limit"), the text that goes with it,
    and who was asked."""
    now, path = start, []
    notes: list[tuple[str, str]] = []
    done: set[tuple[str, str, str]] = set()
    while len(path) < most:
        path.append(now)
        kind, *rest = agents[now](task, list(notes))
        if kind == "answer":
            return "answer", rest[0], path
        to, note = rest
        if to not in agents:
            notes.append(("run", f"there is no agent {to}"))
        elif (now, to, note) in done:
            return "circle", note, path
        else:
            done.add((now, to, note))
            notes.append((now, note))
            now = to
    return "limit", "", path
