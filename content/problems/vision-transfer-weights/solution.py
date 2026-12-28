import numpy as np


def take_over(
    source: dict[str, np.ndarray], target: dict[str, np.ndarray], least: float = 0.5
) -> tuple[dict[str, np.ndarray], dict[str, list[str]]]:
    """The weights of target, with those from source where name and shape fit,
    and a report of what was done.

    The report has the sorted lists taken, other_shape, not_in_source and unused.
    ValueError if too little fits.
    """
    first = {name.split(".", 1)[0] + "." for name in source if "." in name}
    if len(first) == 1 and all("." in name for name in source):
        prefix = first.pop()
        if not any(name.startswith(prefix) for name in target):
            source = {name.removeprefix(prefix): w for name, w in source.items()}

    fits = {
        name
        for name, w in target.items()
        if name in source and source[name].shape == w.shape
    }
    weights = {
        name: (source if name in fits else target)[name].copy() for name in target
    }
    report = {
        "taken": sorted(fits),
        "other_shape": sorted((source.keys() & target.keys()) - fits),
        "not_in_source": sorted(target.keys() - source.keys()),
        "unused": sorted(source.keys() - target.keys()),
    }
    if source and sum(target[name].size for name in fits) < least * sum(
        w.size for w in target.values()
    ):
        raise ValueError(f"only {len(fits)} of {len(target)} arrays fit: {report}")
    return weights, report
