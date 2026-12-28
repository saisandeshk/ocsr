def diff(old: dict[str, str], new: dict[str, str]) -> dict[str, list]:
    """changed, moved, removed and added files between two manifests (path to hash).

    moved: pairs of paths.
    """
    gone: dict[str, list[str]] = {}
    for path in sorted(old.keys() - new.keys()):
        gone.setdefault(old[path], []).append(path)
    moved, added = [], []
    for path in sorted(new.keys() - old.keys()):
        if gone.get(new[path]):
            moved.append((gone[new[path]].pop(0), path))
        else:
            added.append(path)
    return {
        "changed": sorted(
            path for path in old.keys() & new.keys() if old[path] != new[path]
        ),
        "moved": sorted(moved),
        "removed": sorted(path for paths in gone.values() for path in paths),
        "added": added,
    }
