import numpy as np


def features(x: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The columns x * x, x * a and a * a, (B, 3)."""
    return np.stack([x * x, x * a, a * a], axis=1)


def goals(
    r: np.ndarray,
    x_next: np.ndarray,
    w_frozen: np.ndarray,
    k_frozen: float,
    gamma: float,
) -> np.ndarray:
    """The goals of the critic, (B,): the reward plus what the frozen pair says about
    the next states."""
    return r + gamma * features(x_next, -k_frozen * x_next) @ w_frozen


def actor_slope(w: np.ndarray, k: float, x: np.ndarray) -> float:
    """How fast the mean value of the actor's own actions grows with k.

    w: (3,), x: (B,).
    """
    a = -k * x
    return float(((w[1] * x + 2 * w[2] * a) * -x).mean())


def ddpg_step(
    w: np.ndarray,
    k: float,
    w_frozen: np.ndarray,
    k_frozen: float,
    batch: tuple[np.ndarray, ...],
    lr_critic: float,
    lr_actor: float,
    gamma: float,
    tau: float,
) -> tuple[np.ndarray, float, np.ndarray, float]:
    """The critic downhill, the actor uphill, both frozen ones a little closer.

    batch: x, a, r, x_next, each (B,).
    """
    x, a, r, x_next = batch
    F = features(x, a)
    error = F @ w - goals(r, x_next, w_frozen, k_frozen, gamma)
    w = w - lr_critic * F.T @ error / len(x)
    k = k + lr_actor * actor_slope(w, k, x)
    return w, k, w_frozen + tau * (w - w_frozen), k_frozen + tau * (k - k_frozen)


# Ready to use:
def drive(steps: int, sigma: float, rng: np.random.Generator) -> list[float]:
    """Drives and learns. Returns k after each step."""
    w, k, w_frozen, k_frozen, ks = np.zeros(3), 0.0, np.zeros(3), 0.0, []
    store = np.zeros((4, steps))
    for n in range(steps):
        if n % 10 == 0:
            x, z = rng.uniform(-1, 1), 0.0
        z = 0.85 * z + sigma * rng.normal()
        a = -k * x + z
        store[:, n] = x, a, -(x**2 + 0.1 * a**2), x + 0.5 * a
        x = store[3, n]
        if n >= 64:
            batch = tuple(store[:, rng.integers(n + 1, size=64)])
            w, k, w_frozen, k_frozen = ddpg_step(
                w, k, w_frozen, k_frozen, batch, 0.3, 0.05, 0.9, 0.02
            )
        ks.append(k)
    return ks
