import numpy as np

from _load import load_solution

momentum_update = load_solution("research-moco-enqueue").momentum_update


def byol_loss(p: np.ndarray, z: np.ndarray) -> tuple[float, np.ndarray]:
    """2 - 2 cos, averaged over the rows of p and z, (N, K),
    and its gradient with respect to p, (N, K)."""
    length = np.linalg.norm(p, axis=1, keepdims=True)
    p, z = p / length, z / np.linalg.norm(z, axis=1, keepdims=True)
    cos = (p * z).sum(axis=1, keepdims=True)
    return float((2 - 2 * cos).mean()), 2 * (cos * p - z) / length / len(p)


def byol_gradients(
    W: np.ndarray, Q: np.ndarray, T: np.ndarray, a: np.ndarray, b: np.ndarray
) -> tuple[float, np.ndarray, np.ndarray]:
    """The loss of both directions, and its gradients with respect to W, (D, K),
    and Q, (K, K)."""
    total, dW, dQ = 0.0, np.zeros_like(W), np.zeros_like(Q)
    for x, y in ((a, b), (b, a)):
        h = x @ W
        loss, grad = byol_loss(h @ Q, y @ T)
        total += loss
        dW += x.T @ (grad @ Q.T)
        dQ += h.T @ grad
    return total, dW, dQ


# Ready to use:


def train(
    predictor: bool, stop_gradient: bool, steps: int = 1000
) -> tuple[float, np.ndarray]:
    """The loss at the end, and the vectors of 1,000 new pictures, (1000, 4)."""
    rng = np.random.default_rng(0)

    def view(content):
        near, noise = (
            content + 0.5 * rng.normal(size=content.shape),
            rng.normal(size=(len(content), 4)),
        )
        return np.concatenate([near, noise, np.ones((len(content), 1))], axis=1)

    W, Q = np.concatenate([rng.normal(size=(6, 4)) / 2, np.zeros((1, 4))]), np.eye(4)
    T = W
    for _ in range(steps):
        content = rng.normal(size=(64, 2))
        a, b = view(content), view(content)
        loss, dW, dQ = byol_gradients(W, Q, T, a, b)
        if not stop_gradient:
            for x, y in ((a, b), (b, a)):
                dW = dW + y.T @ byol_loss(y @ T, x @ W @ Q)[1]
        W, Q = W - 0.2 * dW, Q - dQ if predictor else Q
        T = momentum_update([T], [W], 0.95)[0] if stop_gradient else W
    return loss, view(rng.normal(size=(1000, 2))) @ W


def alike(Z: np.ndarray) -> float:
    """The length of the mean of all directions: 1 if all rows of Z, (N, K),
    point the same way."""
    return float(
        np.linalg.norm((Z / np.linalg.norm(Z, axis=1, keepdims=True)).mean(axis=0))
    )
