import numpy as np

from _load import load_solution

init = load_solution("rl-nn-layers").init
forward = load_solution("rl-nn-layers").forward
backward = load_solution("rl-nn-layers").backward


def exploration(step: int, start: float, end: float, decay_steps: int) -> float:
    """The probability of a random action at this step."""
    return start + (end - start) * min(1.0, step / decay_steps)


def targets(
    r: np.ndarray, done: np.ndarray, q_next: np.ndarray, gamma: float
) -> np.ndarray:
    """The goals (B,) from the rewards (B,), done (B,) and the values at the next
    states (B, K)."""
    return r + gamma * (1 - done) * q_next.max(axis=1)


def dqn_step(
    net: list[np.ndarray],
    frozen: list[np.ndarray],
    batch: tuple[np.ndarray, ...],
    lr: float,
    gamma: float,
    clip: float,
) -> float:
    """One step on the Huber loss of a batch (x, a, r, x_next, done), in place.

    Returns the loss from before.
    """
    x, a, r, x_next, done = batch
    y = targets(r, done, forward(frozen, x_next)[1], gamma)
    h, q = forward(net, x)
    rows = np.arange(len(x))
    error = q[rows, a] - y
    size = np.abs(error)
    loss = np.where(size <= clip, error**2 / 2, clip * (size - clip / 2)).mean()
    g = np.zeros_like(q)
    g[rows, a] = np.clip(error, -clip, clip) / len(x)
    for weights, slope in zip(net, backward(net, x, h, g)):
        weights -= lr * slope
    return float(loss)


# Ready to use:


def picture(state: tuple[int, int, int]) -> np.ndarray:
    """The 30 pixels of a state (column of the ball, row of the ball,
    column of the paddle)."""
    pixels = np.zeros((6, 5))
    pixels[state[1], state[0]] = pixels[5, state[2]] = 1
    return pixels.ravel()


def show(state: tuple[int, int, int]) -> str:
    """The picture as text."""
    return "\n".join(
        "".join(".#"[int(p)] for p in row) for row in picture(state).reshape(6, 5)
    )


def move(
    state: tuple[int, int, int], a: int
) -> tuple[tuple[int, int, int], float, bool]:
    """The ball falls by one row, the paddle goes left (0),
    stays (1) or goes right (2)."""
    ball, row, paddle = state
    paddle, row = min(4, max(0, paddle + a - 1)), row + 1
    return (
        (ball, row, paddle),
        0.0 if row < 5 else 1.0 if ball == paddle else -1.0,
        row == 5,
    )


def train(steps: int, rng: np.random.Generator) -> tuple[list[np.ndarray], list[float]]:
    """Plays and learns. Returns the network and the result of each game."""
    net, results = init(30, 32, 3, rng), []
    store = (
        np.zeros((steps, 30)),
        np.zeros(steps, int),
        np.zeros(steps),
        np.zeros((steps, 30)),
        np.zeros(steps),
    )
    state = (int(rng.integers(5)), 0, 2)
    for n in range(steps):
        if n % 200 == 0:
            frozen = [w.copy() for w in net]
        x = picture(state)
        if rng.random() < exploration(n, 1.0, 0.1, 1500):
            a = int(rng.integers(3))
        else:
            a = int(forward(net, x[None])[1][0].argmax())
        state, r, done = move(state, a)
        for column, value in zip(store, (x, a, r, picture(state), done)):
            column[n] = value
        if done:
            results.append(r)
            state = (int(rng.integers(5)), 0, 2)
        if n >= 100:
            k = rng.integers(n + 1, size=32)
            dqn_step(net, frozen, tuple(column[k] for column in store), 0.1, 0.9, 1.0)
    return net, results


def caught(net: list[np.ndarray]) -> int:
    """How many of the five balls, one for each column,
    the player catches without chance."""
    won = 0
    for ball in range(5):
        state, done = (ball, 0, 2), False
        while not done:
            state, r, done = move(
                state, int(forward(net, picture(state)[None])[1][0].argmax())
            )
        won += r > 0
    return won
