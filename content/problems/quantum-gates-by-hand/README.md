---
name: quantum-gates-by-hand
title: Two qubits that always agree (gates, entanglement and measuring)
tags: [quantum computing, simulation]
difficulty: Intermediate
---

## Statement

A bit is 0 or 1. The state of $n$ *qubits* is a vector of $2^n$ complex numbers, one for each combination of $n$ bits. They are called amplitudes. If one measures, a combination comes out with a probability of its amplitude's square, $|a|^2$. Until then all of them take part, and unlike probabilities they can be negative and cancel each other. With a simulator of thirty lines, one can see everything that is said about quantum computers happen, for up to some twenty qubits.

Qubit 0 is the leftmost bit. So for three qubits, the entry with the number 5, in bits `101`, belongs to "qubit 0 is 1, qubit 1 is 0, qubit 2 is 1". Write

- `apply(state, gate, qubits)`: the new state after a gate. `gate` is a matrix of shape $(2^k, 2^k)$ and `qubits` a list of $k$ different numbers. For each combination of the *other* bits, the $2^k$ amplitudes that belong to the listed qubits are multiplied by the matrix. The first qubit in the list is the leftmost bit of the matrix's rows and columns.
- `measure(state, qubit, rng)`: looks at one qubit and returns `(bit, after)`. The probability of a 1 is the sum of $|a|^2$ over all entries in which this qubit is 1. The bit is 1 if `rng.random()` is below it. In the state after that, all entries with the other bit are 0, and the rest is divided by a number that makes the sum of all $|a|^2$ equal to 1.

Three gates are given: `H` turns a 0 into an even mix, `X` flips a bit, and `CNOT` flips its second qubit if the first one is 1. So is `zeros(n)`, the state in which all qubits are 0.

### Example

`H` once and twice on a single qubit. Then a pair, made with `H` and `CNOT`, that is measured a thousand times.

```python
one = apply(zeros(1), H, [0])
print(one.real.round(3), apply(one, H, [0]).real.round(3))
pair = apply(apply(zeros(2), H, [0]), CNOT, [0, 1])
print(pair.real.round(3))
rng, seen = np.random.default_rng(0), {}
for _ in range(1000):
    a, after = measure(pair, 0, rng)
    b, after = measure(after, 1, rng)
    seen[a, b] = seen.get((a, b), 0) + 1
print(seen)
```

```text output
[0.707 0.707] [1. 0.]
[0.707 0.    0.    0.707]
{(0, 0): 513, (1, 1): 487}
```

After one `H`, both results are equally likely. After the second one, the 0 is certain again. A coin that is tossed twice does not do that. The pair gives 0 and 0 or 1 and 1, and never two different bits.

### Rules

- `state` has the shape $(2^n,)$, and its entries are real or complex. `apply` and the state after `measure` have the same shape. The states that are passed in are not changed.
- `gate` may be complex, and the qubits in the list may stand in any order: `[2, 0]` is not the same as `[0, 2]`.
- `measure` calls `rng.random()` once. The bit is a Python `int`.
- No matrix of $2^n \times 2^n$ is built. 20 qubits are tested.

### Hints

<details>
<summary>Hint 1: an axis for each qubit</summary>

`state.reshape([2] * n)` is an array with one axis for each qubit, in the right order. The number of a qubit is then the number of its axis.

</details>

<details>
<summary>Hint 2: the listed axes to the front</summary>

`np.moveaxis` can bring several axes to the front, in the order of a list. Then everything is a matrix with $2^k$ rows, and a column for each combination of the other bits. What has to be done after the product?

</details>

<details>
<summary>Hint 3: measuring</summary>

If the axis of the measured qubit stands in front, the array has two halves. One is kept, and the other becomes 0.

</details>

## Theory

### Why two H undo each other

$$H = \frac{1}{\sqrt 2}\begin{pmatrix} 1 & 1 \\ 1 & -1 \end{pmatrix}$$

Applied to $(1, 0)$, it gives $\frac{1}{\sqrt2}(1, 1)$. From there, two paths lead to the result 1, with the amplitudes $\frac12$ and $-\frac12$. They cancel. The two paths to the result 0 have $\frac12$ each and add up to 1. Every quantum algorithm works like this: the paths to wrong answers should cancel, and those to right answers add up.

### What is special about the pair

If each of two qubits had a state of its own, $(a_0, a_1)$ and $(b_0, b_1)$, their common state would be $(a_0b_0,\ a_0b_1,\ a_1b_0,\ a_1b_1)$. For these four numbers, the product of the outer two equals the product of the inner two. For the pair, one is $\frac12$ and the other 0. So it cannot be divided into two states. Such qubits are called *entangled*.

Two coins that were glued together would also always agree. What no coins can imitate shows when each side chooses between several gates before it measures: then the agreement is stronger than any plan made in advance allows (Bell's inequality).

## Explanation

A gate on $k$ of $n$ qubits touches all $2^n$ numbers, but only in groups of $2^k$. The reshaping makes these groups the columns of a matrix, so NumPy does all of them with one product. The full matrix of $2^n \times 2^n$ would have $10^{12}$ entries for 20 qubits.

The most frequent mistake is the way back. After the product, the listed axes stand in front and have to return to their places. With a gate on qubit 0 one does not notice it if this is forgotten. The second is the order of the bits. This page counts from the left, as most books do. Qiskit counts from the right, so its matrix for `CNOT` looks different.

Each further qubit doubles the memory: 30 qubits need 16 GB, and 50 more than any computer has. This is the reason to build the real thing. But it gives no access to the $2^n$ numbers. One measurement returns $n$ bits, and the state is gone.

## Afterwards

<details>
<summary>What describes the state of n qubits, and what does one see when one measures?</summary>

2ⁿ complex amplitudes. One sees a single combination of n bits, with a probability of the square of its amplitude.

</details>

<details>
<summary>What can amplitudes do that probabilities cannot?</summary>

Cancel each other, since they can be negative or complex. That is why two H give back what was there before.

</details>

<details>
<summary>When are two qubits entangled?</summary>

If their common state is not a product of a state for each of them. Measuring one then changes what is known about the other.

</details>
