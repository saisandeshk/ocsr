import numpy as np


def apply(state: np.ndarray, gate: np.ndarray, qubits: list[int]) -> np.ndarray:
    """The state after a gate on some of the qubits. Qubit 0 is the leftmost bit.

    state: (2**n,), gate: (2**k, 2**k) for k qubits. Returns (2**n,).
    """
    n, front = len(state).bit_length() - 1, range(len(qubits))
    axes = np.moveaxis(state.reshape([2] * n), qubits, front)
    after = (gate @ axes.reshape(len(gate), -1)).reshape(axes.shape)
    return np.moveaxis(after, front, qubits).reshape(-1)


def measure(
    state: np.ndarray, qubit: int, rng: np.random.Generator
) -> tuple[int, np.ndarray]:
    """Looks at one qubit: the bit that comes out, and the state after that, (2**n,)."""
    # The bits before the qubit, the qubit itself, and those after it.
    after = state.reshape(2**qubit, 2, -1).copy()
    chance = np.sum(np.abs(after[:, 1]) ** 2)
    bit = int(rng.random() < chance)
    after[:, 1 - bit] = 0
    return bit, (after / np.linalg.norm(after)).reshape(-1)


# Ready to use:

H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
X = np.array([[0, 1], [1, 0]])
CNOT = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]])


def zeros(n: int) -> np.ndarray:
    """The state (2**n,) in which all n qubits are 0."""
    state = np.zeros(2**n, dtype=complex)
    state[0] = 1
    return state
