import numpy as np

Params = dict[str, np.ndarray]


def norm_backward(G: np.ndarray, X: np.ndarray) -> np.ndarray:
    """
    G: shape (T, d), the gradient at norm(X)
    returns: shape (T, d), the gradient at X
    """
    ...


def attention_backward(
    G: np.ndarray, A: np.ndarray, p: Params
) -> tuple[np.ndarray, Params]:
    """
    G: shape (T, d), the gradient at attention(A, p)
    returns: the gradient at A, (T, d), and those of query, key, value and out
    """
    ...


def gradients(p: Params, tokens: np.ndarray) -> tuple[float, Params]:
    """
    tokens: shape (T + 1,)
    returns: the loss, and the gradient of each parameter
    """
    ...


# Ready to use:


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def norm(X: np.ndarray) -> np.ndarray:
    return X / np.sqrt((X**2).mean(axis=-1, keepdims=True))


def weights(A: np.ndarray, p: Params) -> np.ndarray:
    """returns: shape (T, T), how much each letter looks at itself and those before"""
    S = (A @ p["query"]) @ (A @ p["key"]).T / np.sqrt(p["key"].shape[1])
    return softmax(np.where(np.tri(len(A), dtype=bool), S, -np.inf))


def attention(A: np.ndarray, p: Params) -> np.ndarray:
    return weights(A, p) @ (A @ p["value"]) @ p["out"]


def scores(p: Params, tokens: np.ndarray) -> np.ndarray:
    """returns: shape (T, C), a score for each letter that could come next"""
    X = p["embed"][tokens] + p["place"][: len(tokens)]
    H = X + attention(norm(X), p)
    Y = H + np.maximum(norm(H) @ p["up"], 0) @ p["down"]
    return Y @ p["embed"].T


def loss(p: Params, tokens: np.ndarray) -> float:
    P = softmax(scores(p, tokens[:-1]))
    return float(-np.log(P[np.arange(len(P)), tokens[1:]]).mean())


def start(letters: int, length: int, rng: np.random.Generator) -> Params:
    """returns: small random parameters of width 24"""
    d, h, m = 24, 16, 64
    shapes = {
        "embed": (letters, d), "place": (length, d),
        "query": (d, h), "key": (d, h), "value": (d, h), "out": (h, d),
        "up": (d, m), "down": (m, d),
    }  # fmt: skip
    return {name: rng.normal(0, 0.2, shape) for name, shape in shapes.items()}
