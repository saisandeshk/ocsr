import numpy as np


def one_tree(dist: np.ndarray) -> tuple[float, np.ndarray]:
    """The shortest tree over the places 1 … n - 1, with the two shortest roads from
    place 0: its length, and the number of roads at each place, (n,).

    dist: (n, n), symmetric. The diagonal means nothing.
    """
    n = len(dist)
    first = 1 + np.argsort(dist[0, 1:])[:2]
    length, degree = dist[0, first].sum(), np.zeros(n, dtype=int)
    degree[0] = 2
    degree[first] += 1
    outside = np.arange(n) > 1
    road, to = dist[1].copy(), np.ones(n, dtype=int)  # the shortest one to the inside
    for _ in range(n - 2):
        i = np.argmin(np.where(outside, road, np.inf))
        length += road[i]
        degree[[i, to[i]]] += 1
        outside[i] = False
        shorter = dist[i] < road
        road[shorter], to[shorter] = dist[i, shorter], i
    return float(length), degree


def tour_bound(dist: np.ndarray, steps: int) -> float:
    """A length that no round trip through all places can stay below."""
    toll, best = np.zeros(len(dist)), -np.inf
    for k in range(steps):
        length, degree = one_tree(dist + toll[:, None] + toll)
        if k == 0:
            step = length / (2 * len(dist))
        best = max(best, length - 2 * toll.sum())
        toll += step * 0.97**k * (degree - 2)
    return float(best)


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
