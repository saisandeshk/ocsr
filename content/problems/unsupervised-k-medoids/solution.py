import numpy as np


def medoid(D: np.ndarray, members: np.ndarray) -> int:
    """The member with the smallest sum of distances to all members.

    D: (N, N). members: point numbers.
    """
    sums = D[np.ix_(members, members)].sum(axis=1)
    return int(members[sums.argmin()])


def k_medoids(
    D: np.ndarray, medoids: np.ndarray, rounds: int = 100
) -> tuple[np.ndarray, np.ndarray]:
    """(labels, medoids) with the shapes (N,) and (K,),
    beginning with the given medoids. D: (N, N)."""
    for _ in range(rounds):
        labels = D[:, medoids].argmin(axis=1)
        groups = [np.flatnonzero(labels == k) for k in range(len(medoids))]
        new = np.array(
            [medoid(D, g) if len(g) else old for g, old in zip(groups, medoids)]
        )
        if np.array_equal(new, medoids):
            break
        medoids = new
    return D[:, medoids].argmin(axis=1), medoids


# Ready to use:


def letters_apart(a: str, b: str) -> int:
    """How many letters must be put in, left out or exchanged to turn one word
    into the other."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        above, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(above[j] + 1, row[-1] + 1, above[j - 1] + (x != y)))
    return row[-1]
