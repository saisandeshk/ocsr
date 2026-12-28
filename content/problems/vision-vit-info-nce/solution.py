import numpy as np


def info_nce(
    images: np.ndarray, texts: np.ndarray, temperature: float = 0.07
) -> tuple[float, np.ndarray]:
    """The loss of picking the right caption for each picture,
    and its derivatives by the scores, (N, N).
    images, texts: (N, D), row i of one belongs to row i of the other."""
    a = images / np.linalg.norm(images, axis=1, keepdims=True)
    b = texts / np.linalg.norm(texts, axis=1, keepdims=True)
    scores = a @ b.T / temperature
    scores = scores - scores.max(axis=1, keepdims=True)
    log_total = np.log(np.exp(scores).sum(axis=1))
    p = np.exp(scores - log_total[:, None])
    N = len(scores)
    return float((log_total - np.diag(scores)).mean()), (p - np.eye(N)) / N
