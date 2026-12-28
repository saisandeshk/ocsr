import numpy as np

from _load import load_solution

build_regression_tree = load_solution(
    "decision-trees-regression-trees"
).build_regression_tree
predict_regression_tree = load_solution(
    "decision-trees-regression-trees"
).predict_regression_tree


def bootstrap_sample_with_oob(
    input: np.ndarray,
    targets: np.ndarray,
    seed: int | np.random.Generator | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A bootstrap sample of the rows and their targets,
    and the numbers of the rows that were never drawn.

    input: (N, D). targets: (N,).
    """
    rows = np.random.default_rng(seed).integers(0, len(input), size=len(input))
    new = np.ones(len(input), dtype=bool)
    new[rows] = False
    return input[rows], targets[rows], np.flatnonzero(new)


def oob_error(
    forest: list[tuple[dict, np.ndarray]], input: np.ndarray, targets: np.ndarray
) -> float:
    """The mean squared error when each row is predicted only by the trees
    that never drew it.

    forest: pairs (tree, oob_indices).
    """
    sums, counts = np.zeros(len(input)), np.zeros(len(input))
    for tree, new in forest:
        if len(new):
            sums[new] += predict_regression_tree(tree, input[new])
            counts[new] += 1
    judged = counts > 0
    if not judged.any():
        return float("nan")
    return float(np.mean((sums[judged] / counts[judged] - targets[judged]) ** 2))


# Ready to use:


def train_random_forest_regressor(
    input: np.ndarray,
    targets: np.ndarray,
    n_trees: int,
    max_depth: int,
    seed: int | np.random.Generator | None = None,
) -> list[tuple[dict, np.ndarray]]:
    """n_trees pairs (tree, oob_indices), each tree grown on a sample of its own."""
    rng = np.random.default_rng(seed)
    forest = []
    for _ in range(n_trees):
        rows, numbers, oob_indices = bootstrap_sample_with_oob(input, targets, rng)
        forest.append((build_regression_tree(rows, numbers, max_depth), oob_indices))
    return forest


def predict_random_forest_regressor(
    forest: list[tuple[dict, np.ndarray]], input: np.ndarray
) -> np.ndarray:
    """The mean of what all trees say, for each row."""
    return np.mean([predict_regression_tree(tree, input) for tree, _ in forest], axis=0)
