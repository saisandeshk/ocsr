import numpy as np


def cosine_search(question: np.ndarray, vectors: np.ndarray, k: int) -> np.ndarray:
    """The indices, (k,), of the vectors, (n, d),
    with the largest cosine to the question, (d,)."""
    cosine = (
        vectors
        @ question
        / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(question))
    )
    return np.argsort(-cosine, kind="stable")[:k]


def center_by_kind(
    vectors: np.ndarray, kinds: list[str]
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """The vectors, (n, d), minus the mean of their kind,
    and the mean, (d,), of each kind."""
    kinds = np.array(kinds)
    means = {
        str(kind): vectors[kinds == kind].mean(axis=0) for kind in np.unique(kinds)
    }
    return vectors - np.array([means[kind] for kind in kinds]), means


def retrieve_across_modalities(
    question: np.ndarray,
    vectors: np.ndarray,
    kinds: list[str],
    k: int,
    question_kind: str = "text",
) -> np.ndarray:
    """The indices, (k,), of the best vectors,
    after the gap between the kinds is closed."""
    centered, means = center_by_kind(vectors, kinds)
    return cosine_search(question - means[question_kind], centered, k)
