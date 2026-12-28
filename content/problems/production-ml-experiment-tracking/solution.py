def effect(runs: list[dict], name: str) -> list[dict]:
    """For runs that are the same in all other settings: lowest,
    mean and highest score for each value of one setting."""
    others = sorted({k for run in runs for k in run["settings"]} - {name})
    groups = []
    for run in runs:
        rest = [run["settings"].get(k) for k in others]
        scores = next((s for r, s in groups if r == rest), None)
        if scores is None:
            groups.append((rest, scores := {}))
        scores.setdefault(run["settings"].get(name), []).append(run["score"])
    return [
        {value: (min(s), sum(s) / len(s), max(s)) for value, s in scores.items()}
        for _, scores in groups
        if len(scores) > 1
    ]
