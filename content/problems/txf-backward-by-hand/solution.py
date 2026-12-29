import numpy as np

Params = dict[str, np.ndarray]


def norm_backward(G: np.ndarray, X: np.ndarray) -> np.ndarray:
    r = np.sqrt((X**2).mean(axis=-1, keepdims=True))
    n = X / r
    return (G - n * (n * G).mean(axis=-1, keepdims=True)) / r


def attention_backward(
    G: np.ndarray, A: np.ndarray, p: Params
) -> tuple[np.ndarray, Params]:
    Q, K, V = A @ p["query"], A @ p["key"], A @ p["value"]
    P = weights(A, p)
    dO = G @ p["out"].T
    dV = P.T @ dO
    dP = dO @ V.T
    dS = P * (dP - (P * dP).sum(axis=-1, keepdims=True)) / np.sqrt(K.shape[1])
    dQ, dK = dS @ K, dS.T @ Q
    dA = dQ @ p["query"].T + dK @ p["key"].T + dV @ p["value"].T
    slopes = {"query": A.T @ dQ, "key": A.T @ dK, "value": A.T @ dV}
    return dA, slopes | {"out": (P @ V).T @ G}


def gradients(p: Params, tokens: np.ndarray) -> tuple[float, Params]:
    read, following = tokens[:-1], tokens[1:]
    T, embed = len(read), p["embed"]
    X = embed[read] + p["place"][:T]
    A = norm(X)
    H = X + attention(A, p)
    C = norm(H)
    R = np.maximum(C @ p["up"], 0)
    Y = H + R @ p["down"]
    P = softmax(Y @ embed.T)
    value = float(-np.log(P[np.arange(T), following]).mean())

    dZ = (P - np.eye(len(embed))[following]) / T
    dY = dZ @ embed
    dU = (dY @ p["down"].T) * (R > 0)
    dH = dY + norm_backward(dU @ p["up"].T, H)
    dA, slopes = attention_backward(dH, A, p)
    dX = dH + norm_backward(dA, X)

    d_embed = dZ.T @ Y
    np.add.at(d_embed, read, dX)
    d_place = np.zeros_like(p["place"])
    d_place[:T] = dX
    slopes |= {"up": C.T @ dU, "down": R.T @ dY}
    return value, slopes | {"embed": d_embed, "place": d_place}


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def norm(X: np.ndarray) -> np.ndarray:
    return X / np.sqrt((X**2).mean(axis=-1, keepdims=True))


def weights(A: np.ndarray, p: Params) -> np.ndarray:
    S = (A @ p["query"]) @ (A @ p["key"]).T / np.sqrt(p["key"].shape[1])
    return softmax(np.where(np.tri(len(A), dtype=bool), S, -np.inf))


def attention(A: np.ndarray, p: Params) -> np.ndarray:
    return weights(A, p) @ (A @ p["value"]) @ p["out"]


def scores(p: Params, tokens: np.ndarray) -> np.ndarray:
    X = p["embed"][tokens] + p["place"][: len(tokens)]
    H = X + attention(norm(X), p)
    Y = H + np.maximum(norm(H) @ p["up"], 0) @ p["down"]
    return Y @ p["embed"].T


def loss(p: Params, tokens: np.ndarray) -> float:
    P = softmax(scores(p, tokens[:-1]))
    return float(-np.log(P[np.arange(len(P)), tokens[1:]]).mean())


def start(letters: int, length: int, rng: np.random.Generator) -> Params:
    d, h, m = 24, 16, 64
    shapes = {
        "embed": (letters, d), "place": (length, d),
        "query": (d, h), "key": (d, h), "value": (d, h), "out": (h, d),
        "up": (d, m), "down": (m, d),
    }  # fmt: skip
    return {name: rng.normal(0, 0.2, shape) for name, shape in shapes.items()}
