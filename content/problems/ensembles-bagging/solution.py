import numpy as np

from _load import load_solution

build_tree = load_solution("decision-trees-best-split-minimal-tree").build_tree


def bootstrap_sample(
    input: np.ndarray, labels: np.ndarray, seed: int | np.random.Generator | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """As many rows as there are, drawn at random with each one put back,
    and their labels.

    input: (N, D). labels: (N,).
    """
    rows = np.random.default_rng(seed).integers(0, len(input), size=len(input))
    return input[rows], labels[rows]


def train_random_forest(
    input: np.ndarray,
    labels: np.ndarray,
    n_trees: int,
    max_depth: int,
    seed: int | np.random.Generator | None = None,
) -> list[dict]:
    """n_trees trees, each grown on a bootstrap sample of its own."""
    rng = np.random.default_rng(
        seed
    )  # one for all trees: each goes on where the last one stopped
    return [
        build_tree(*bootstrap_sample(input, labels, rng), max_depth)
        for _ in range(n_trees)
    ]
