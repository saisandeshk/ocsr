import numpy as np


def label_components(mask: np.ndarray, neighbors: int = 4) -> tuple[np.ndarray, int]:
    """The number of its thing for each pixel, (H, W), 0 for the background,
    and how many things there are."""
    H, W = mask.shape
    around = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)]
    around = [
        d
        for d in around
        if abs(d[0]) + abs(d[1]) in ((1,) if neighbors == 4 else (1, 2))
    ]
    labels, count = np.zeros((H, W), dtype=int), 0
    for start in zip(*np.nonzero(mask)):
        if labels[start]:
            continue
        count += 1
        labels[start] = count
        waiting = [start]
        while waiting:
            r, c = waiting.pop()
            for dr, dc in around:
                y, x = r + dr, c + dc
                if 0 <= y < H and 0 <= x < W and mask[y, x] and not labels[y, x]:
                    labels[y, x] = count
                    waiting.append((y, x))
    return labels, count


def measure(
    labels: np.ndarray, count: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The area, (count,), the center, (count, 2), and the box, (count, 4),
    of each thing."""
    places = np.argwhere(labels)
    thing = labels[labels > 0] - 1
    areas = np.bincount(thing, minlength=count)
    sums = [
        np.bincount(thing, weights=places[:, axis], minlength=count) for axis in (0, 1)
    ]
    first = np.full((count, 2), max(labels.shape))
    last = np.full((count, 2), -1)
    np.minimum.at(first, thing, places)
    np.maximum.at(last, thing, places)
    return areas, np.stack(sums, axis=1) / areas[:, None], np.hstack([first, last])
