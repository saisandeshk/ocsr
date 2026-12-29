import numpy as np


def star_sum(
    keys: dict[str, "Column"],
    passes: dict[str, np.ndarray],
    codes: tuple[str, np.ndarray],
    amount: "Column",
) -> np.ndarray:
    """The sum of the amounts for each group, over all sales that pass."""
    places = None
    for name in sorted(passes, key=lambda name: passes[name].mean()):
        fits = passes[name][keys[name].read(places)]
        places = np.flatnonzero(fits) if places is None else places[fits]
    name, groups = codes
    return np.bincount(
        groups[keys[name].read(places)],
        weights=amount.read(places),
        minlength=groups.max() + 1,
    )


# Ready to use:


class Column:
    """The values of one column on the disk. It counts how many were read."""

    def __init__(self, values: np.ndarray):
        self._values = values
        self.count = 0

    def read(self, places: np.ndarray | None = None) -> np.ndarray:
        """All values, or those at the places."""
        found = self._values if places is None else self._values[places]
        self.count += len(found)
        return found
