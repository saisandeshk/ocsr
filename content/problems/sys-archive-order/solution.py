from collections import deque

Files = dict[str, list[tuple[str, set[str], set[str]]]]


def link(files: Files, line: list[str]) -> tuple[list[str], list[str]]:
    taken: list[str] = []
    defined: set[str] = set()
    needed: set[str] = set()

    def scan(members, always: bool) -> bool:
        before = len(taken)
        for name, defines, needs in members:
            if name not in taken and (always or defines & (needed - defined)):
                taken.append(name)
                defined.update(defines)
                needed.update(needs)
        return len(taken) > before

    for file in line:
        if file.endswith(".a"):
            while scan(files[file], always=False):
                pass
        else:
            scan(files[file], always=True)
    return taken, sorted(needed - defined)


def shortest(files: Files, objects: list[str], archives: list[str]) -> list[str] | None:
    seen = set()
    queue = deque([[]])
    while queue:
        behind = queue.popleft()
        taken, missing = link(files, objects + behind)
        if not missing:
            return behind
        if frozenset(taken) not in seen:
            seen.add(frozenset(taken))
            queue.extend([*behind, archive] for archive in archives)
    return None
