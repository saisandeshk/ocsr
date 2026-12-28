import numpy as np


def topic_conditional(
    text_counts: np.ndarray,
    word_counts: np.ndarray,
    totals: np.ndarray,
    alpha: float,
    beta: float,
    V: int,
) -> np.ndarray:
    """The probability of each topic for one place, (K,),
    from the counts of all other places, (K,) each."""
    weights = (text_counts + alpha) * (word_counts + beta) / (totals + V * beta)
    return weights / weights.sum()


def _count(
    docs: np.ndarray, words: np.ndarray, topics: np.ndarray, K: int, V: int
) -> tuple[np.ndarray, np.ndarray]:
    """Places for each text and topic, (D, K), and for each topic and word, (K, V)."""
    n, m = np.zeros((docs.max() + 1, K)), np.zeros((K, V))
    np.add.at(n, (docs, topics), 1)
    np.add.at(m, (topics, words), 1)
    return n, m


def sweep(
    docs: np.ndarray,
    words: np.ndarray,
    topics: np.ndarray,
    K: int,
    V: int,
    alpha: float,
    beta: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """The topics, (T,), after each place has drawn a new one in turn.

    docs, words, topics: (T,).
    """
    n, m = _count(docs, words, topics, K, V)
    totals, topics = m.sum(axis=1), topics.copy()
    for i, (d, w) in enumerate(zip(docs, words)):
        k = topics[i]
        n[d, k], m[k, w], totals[k] = n[d, k] - 1, m[k, w] - 1, totals[k] - 1
        k = topics[i] = rng.choice(
            K, p=topic_conditional(n[d], m[:, w], totals, alpha, beta, V)
        )
        n[d, k], m[k, w], totals[k] = n[d, k] + 1, m[k, w] + 1, totals[k] + 1
    return topics


def estimates(
    docs: np.ndarray,
    words: np.ndarray,
    topics: np.ndarray,
    K: int,
    V: int,
    alpha: float,
    beta: float,
) -> tuple[np.ndarray, np.ndarray]:
    """(theta, phi): the topics of each text, (D, K),
    and the words of each topic, (K, V), as shares."""
    n, m = _count(docs, words, topics, K, V)
    theta, phi = n + alpha, m + beta
    return theta / theta.sum(axis=1, keepdims=True), phi / phi.sum(
        axis=1, keepdims=True
    )
