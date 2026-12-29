import numpy as np

from _load import load_solution

mod = load_solution(__file__)
apply, measure = mod.apply, mod.measure

H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
X = np.array([[0, 1], [1, 0]])
CNOT = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]])


class Fixed:
    """A generator whose next number is known. It gives only one."""

    def __init__(self, number):
        self.numbers = [number]

    def random(self):
        return self.numbers.pop()


def basis(bits):
    state = np.zeros(2 ** len(bits), dtype=complex)
    state[int(bits, 2)] = 1
    return state


def some_state(n, seed):
    rng = np.random.default_rng(seed)
    state = rng.normal(size=2**n) + 1j * rng.normal(size=2**n)
    return state / np.linalg.norm(state)


def some_gate(k, seed):
    rng = np.random.default_rng(seed)
    q, _ = np.linalg.qr(
        rng.normal(size=(2**k,) * 2) + 1j * rng.normal(size=(2**k,) * 2)
    )
    return q


def by_loops(state, gate, qubits):
    """The definition: from every column of the gate to every row."""
    n = int(np.log2(len(state)))
    after = np.zeros(len(state), dtype=complex)
    for number, amplitude in enumerate(state):
        bits = list(np.binary_repr(number, n))
        column = int("".join(bits[q] for q in qubits), 2)
        for row in range(len(gate)):
            for q, bit in zip(qubits, np.binary_repr(row, len(qubits))):
                bits[q] = bit
            after[int("".join(bits), 2)] += gate[row, column] * amplitude
    return after


def test_flipping_each_of_three_qubits():
    for q, want in enumerate(("100", "010", "001")):
        assert np.allclose(apply(basis("000"), X, [q]), basis(want))


def test_two_h_give_back_what_was_there():
    once = apply(basis("0"), H, [0])
    assert np.allclose(once, [np.sqrt(0.5)] * 2)
    assert np.allclose(apply(once, H, [0]), [1, 0])


def test_the_first_qubit_in_the_list_controls():
    assert np.allclose(apply(basis("100"), CNOT, [0, 2]), basis("101"))
    assert np.allclose(apply(basis("100"), CNOT, [2, 0]), basis("100"))
    assert np.allclose(apply(basis("001"), CNOT, [2, 0]), basis("101"))


def test_any_gate_on_any_qubits_agrees_with_the_loops():
    state = some_state(4, 0)
    for qubits in ([0], [2], [3], [1, 3], [3, 0], [2, 1], [3, 0, 2], [1, 2, 0]):
        gate = some_gate(len(qubits), len(qubits))
        got = apply(state, gate, qubits)
        assert got.shape == (16,) and np.allclose(got, by_loops(state, gate, qubits))


def test_twenty_qubits_that_all_agree():
    n = 20
    state = np.zeros(2**n, dtype=complex)
    state[0] = 1
    state = apply(state, H, [0])
    for q in range(1, n):
        state = apply(state, CNOT, [q - 1, q])
    assert np.allclose(state[[0, -1]], np.sqrt(0.5))
    assert np.isclose(np.sum(np.abs(state) ** 2), 1)


def test_the_chance_of_a_one_is_the_sum_of_squares():
    state = np.array([0.1, 0.7, 0.5, 0.5])  # squares: 0.01, 0.49, 0.25, 0.25
    assert measure(state, 0, Fixed(0.499))[0] == 1
    assert measure(state, 0, Fixed(0.501))[0] == 0
    assert measure(state, 1, Fixed(0.739))[0] == 1
    assert measure(state, 1, Fixed(0.741))[0] == 0


def test_the_state_after_measuring_fits_the_bit():
    state = np.array([0.1, 0.7, 0.5, 0.5])
    bit, after = measure(state, 0, Fixed(0.9))
    assert bit == 0 and np.allclose(after, np.array([0.1, 0.7, 0, 0]) / np.sqrt(0.5))
    bit, after = measure(state, 1, Fixed(0.1))
    assert bit == 1 and np.allclose(after, np.array([0, 0.7, 0, 0.5]) / np.sqrt(0.74))


def test_a_certain_bit_stays_certain():
    for u in (0.0, 0.5, 0.999):
        assert measure(basis("01"), 0, Fixed(u))[0] == 0
        assert measure(basis("01"), 1, Fixed(u))[0] == 1


def test_a_complex_state_is_measured_by_its_absolute_values():
    state = np.array([0.6, 0.8j])
    bit, after = measure(state, 0, Fixed(0.63))
    assert bit == 1 and np.allclose(np.abs(after), [0, 1])
    assert measure(state, 0, Fixed(0.65))[0] == 0


def test_the_second_of_a_pair_always_agrees():
    pair = apply(apply(basis("00"), H, [0]), CNOT, [0, 1])
    rng = np.random.default_rng(1)
    first = []
    for _ in range(300):
        a, after = measure(pair, 1, rng)
        b, _ = measure(after, 0, rng)
        assert a == b and type(a) is int
        first.append(a)
    assert 0.4 < np.mean(first) < 0.6


def test_the_states_passed_in_stay_the_same():
    state = some_state(3, 5)
    before = state.copy()
    apply(state, X, [1])
    measure(state, 2, Fixed(0.5))
    assert np.array_equal(state, before)
