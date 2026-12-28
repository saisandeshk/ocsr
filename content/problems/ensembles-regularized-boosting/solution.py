import numpy as np

from _load import load_solution

predict_regression_tree = load_solution(
    "decision-trees-regression-trees"
).predict_regression_tree


def find_best_regularized_split(
    input: np.ndarray, gradients: np.ndarray, hessians: np.ndarray, lam: float
) -> tuple[int, float, float] | None:
    """The question "feature <= threshold" that is worth most,
    as (feature, threshold, gain), or None.

    input: (N, D). gradients and hessians: (N,).
    """
    G, H = gradients.sum(), hessians.sum()
    best, most = None, 0.0
    for feature in range(input.shape[1]):
        order = np.argsort(input[:, feature], kind="stable")
        values = input[order, feature]
        # The sums on the left of each border between two rows.
        # There is none behind the last row.
        left_G, left_H = (
            np.cumsum(gradients[order])[:-1],
            np.cumsum(hessians[order])[:-1],
        )
        gains = (
            left_G**2 / (left_H + lam)
            + (G - left_G) ** 2 / (H - left_H + lam)
            - G**2 / (H + lam)
        ) / 2
        gains[values[:-1] == values[1:]] = -np.inf
        if len(gains) and gains.max() > most + 1e-12:
            i = np.flatnonzero(gains > gains.max() - 1e-12)[0]
            best, most = (
                (feature, float((values[i] + values[i + 1]) / 2), float(gains[i])),
                gains[i],
            )
    return best


def build_regularized_tree(
    input: np.ndarray,
    gradients: np.ndarray,
    hessians: np.ndarray,
    max_depth: int,
    lam: float,
) -> dict:
    """{"leaf": True, "prediction": -G / (H + lam)} or {"leaf": False, "feature",
    "threshold", "left", "right"}."""
    split = (
        find_best_regularized_split(input, gradients, hessians, lam)
        if max_depth > 0
        else None
    )
    if split is None:
        return {
            "leaf": True,
            "prediction": xgboost_leaf_value(gradients, hessians, lam),
        }
    feature, threshold, _ = split
    left = input[:, feature] <= threshold
    return {
        "leaf": False,
        "feature": feature,
        "threshold": threshold,
        "left": build_regularized_tree(
            input[left], gradients[left], hessians[left], max_depth - 1, lam
        ),
        "right": build_regularized_tree(
            input[~left], gradients[~left], hessians[~left], max_depth - 1, lam
        ),
    }


# Ready to use:


def xgboost_leaf_value(
    gradients: np.ndarray, hessians: np.ndarray, lam: float
) -> float:
    """The best value for a leaf with these rows."""
    return float(-gradients.sum() / (hessians.sum() + lam))


def xgboost_split_gain(
    gradients: np.ndarray, hessians: np.ndarray, left_mask: np.ndarray, lam: float
) -> float:
    """What a single question is worth that sends the rows of left_mask to the left."""

    def saved(rows):
        return gradients[rows].sum() ** 2 / (hessians[rows].sum() + lam)

    return float((saved(left_mask) + saved(~left_mask) - saved(slice(None))) / 2)


def train_regularized_boosting(
    input: np.ndarray,
    targets: np.ndarray,
    n_trees: int,
    max_depth: int,
    learning_rate: float,
    lam: float,
) -> tuple[float, list[dict]]:
    """Gradient boosting for the squared error: g is prediction minus target,
    and h is 1 for every row."""
    start = float(targets.mean())
    predictions, trees = np.full(len(targets), start), []
    for _ in range(n_trees):
        tree = build_regularized_tree(
            input, predictions - targets, np.ones(len(targets)), max_depth, lam
        )
        predictions = predictions + learning_rate * predict_regression_tree(tree, input)
        trees.append(tree)
    return start, trees


def predict_regularized_boosting(
    initial_prediction: float,
    trees: list[dict],
    learning_rate: float,
    input: np.ndarray,
) -> np.ndarray:
    return initial_prediction + learning_rate * sum(
        predict_regression_tree(tree, input) for tree in trees
    )
