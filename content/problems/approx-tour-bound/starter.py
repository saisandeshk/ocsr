import numpy as np


def one_tree(dist: np.ndarray) -> tuple[float, np.ndarray]:
    """The shortest tree over the places 1 … n - 1, with the two shortest roads from
    place 0: its length, and the number of roads at each place, (n,).

    dist: (n, n), symmetric. The diagonal means nothing.
    """
    ...


def tour_bound(dist: np.ndarray, steps: int) -> float:
    """A length that no round trip through all places can stay below."""
    ...


# Ready to use:


def round_trip(dist: np.ndarray) -> list[int]:
    """A rather short round trip: always to the nearest place, and then two roads are
    replaced by two others as long as that helps."""
    n, trip = len(dist), [0]
    left = set(range(1, n))
    while left:
        trip.append(min(left, key=lambda j: (dist[trip[-1], j], j)))
        left.remove(trip[-1])
    better = True
    while better:
        better = False
        for i in range(n - 1):
            for j in range(i + 2, n if i else n - 1):
                a, b, c, d = trip[i], trip[i + 1], trip[j], trip[(j + 1) % n]
                if dist[a, c] + dist[b, d] < dist[a, b] + dist[c, d] - 1e-12:
                    trip[i + 1 : j + 1] = trip[i + 1 : j + 1][::-1]
                    better = True
    return trip
