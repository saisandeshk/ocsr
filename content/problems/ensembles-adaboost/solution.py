import numpy as np

from _load import load_solution

build_tree = load_solution("decision-trees-best-split-minimal-tree").build_tree
predict_tree = load_solution("decision-trees-best-split-minimal-tree").predict_tree


def adaboost_train(
    input: np.ndarray,
    labels: np.ndarray,
    n_rounds: int,
    max_depth: int = 1,
    seed: int | None = None,
) -> list[tuple[dict, float]]:
    """Trees that each care most about the rows that were wrong before,
    with their say in the vote.

    input: (N, D). labels: (N,), each -1 or 1.
    """
    rng = np.random.default_rng(seed)
    weights, ensemble = np.full(len(input), 1 / len(input)), []
    for _ in range(n_rounds):
        rows = rng.choice(len(input), size=len(input), p=weights)
        tree = build_tree(input[rows], labels[rows], max_depth)
        predictions = predict_tree(tree, input)
        wrong = np.clip(weights[predictions != labels].sum(), 1e-10, 1 - 1e-10)
        alpha = float(np.log((1 - wrong) / wrong) / 2)
        weights = weights * np.exp(-alpha * labels * predictions)
        weights /= weights.sum()
        ensemble.append((tree, alpha))
    return ensemble


def adaboost_predict(
    ensemble: list[tuple[dict, float]], input: np.ndarray
) -> np.ndarray:
    """The vote of the trees for each row, -1 or 1. input: (M, D). Returns (M,)."""
    votes = sum(alpha * predict_tree(tree, input) for tree, alpha in ensemble)
    return np.where(votes >= 0, 1, -1)
