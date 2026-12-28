---
name: hmm-forward-likelihood
title: Is the casino cheating? (hidden Markov model, forward)
tags: [probability, sequences, numerics]
difficulty: Intermediate
---

## Statement

A casino has a fair die and a loaded one, which shows a six half of the time. Now and then the dealer exchanges them. You see the numbers and never the die. A *hidden Markov model* describes this: a hidden state (which die) that changes from step to step with fixed probabilities, and in each step a visible symbol that depends only on the state.

There are $K$ states and $M$ symbols.

| | | |
| --- | --- | --- |
| `pi` | $(K,)$ | the probability of each state in the first step |
| `A` | $(K, K)$ | `A[i, j]`: from state $i$ to state $j$ in the next step |
| `B` | $(K, M)$ | `B[i, m]`: state $i$ shows the symbol $m$ |

The *forward algorithm* reads the sequence once, from left to right, and keeps for each state the probability that we are in it now, given everything seen so far. In each step:

1. Before the symbol is seen, the state may change: the probability of state $j$ is $\sum_i p_i A_{ij}$. In the first step it is $\pi_j$.
2. The symbol $o$ is seen: multiply by $B_{jo}$. The sum over all $j$ is the probability of this symbol, given all earlier ones. Divide by it.

The probability of the whole sequence is the product of these sums.

Write `forward(pi, A, B, symbols)`. `symbols` is an array of $T$ whole numbers from $0$ to $M - 1$. Return the pair `(states, log_likelihood)`: the probabilities after each step, $(T, K)$, and the natural logarithm of the probability of the whole sequence, as a `float`.

### Example

Twelve throws, with the sixes in the middle. The second column is the suspicion that the loaded die is in use. Then 2,000 throws: does the model with two dice explain them better than an honest one?

```python
pi, A = np.array([0.5, 0.5]), np.array([[0.95, 0.05], [0.1, 0.9]])
B = np.array([[1 / 6] * 6, [0.1] * 5 + [0.5]])
throws = np.array([1, 3, 2, 6, 6, 5, 6, 6, 6, 2, 4, 1]) - 1
states, _ = forward(pi, A, B, throws)
print(states[:, 1].round(2))

rng, die, long = np.random.default_rng(0), 0, []
for _ in range(2000):
    die = rng.choice(2, p=A[die])
    long.append(rng.choice(6, p=B[die]))
casino = forward(pi, A, B, np.array(long))[1]
honest = 2000 * np.log(1 / 6)
print(round(casino, 1), round(honest, 1), np.exp(casino))
```

```text output
[0.38 0.26 0.18 0.44 0.69 0.51 0.74 0.86 0.92 0.74 0.56 0.4 ]
-3518.8 -3583.5 0.0
```

### Rules

- The sequence has at least one symbol, and its probability is above 0.
- A sequence can have 10,000 steps. Its probability is far below what a float can hold, and its logarithm is not.
- A loop over the steps is fine, one over the states is not needed.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one step in one line</summary>

`p @ A` is the sum over the old states for each new one. `B[:, o]` is the column of the symbol: how likely each state shows it.

</details>

<details>
<summary>Hint 2: where the likelihood comes from</summary>

You divide by a sum in each step. Do not throw these sums away. What is the logarithm of their product?

</details>

## Theory

### Why not add up all paths?

The probability of the sequence is a sum over all possible sequences of states. For two states and 100 steps, that are $2^{100}$ of them. But the future depends only on the current state, and not on how one got there. So all paths that end in the same state can be put together into one number. After each step there are $K$ numbers, and the next step costs $K^2$ multiplications. The whole sequence costs $T K^2$.

### Why one divides in each step

Without the division, the numbers would be the probability of the state *and* everything seen so far. They shrink with each symbol, by a factor of about 6 here, and after 400 steps they are 0 for a computer. The divided ones always add up to 1. What was divided away is the probability of the symbol given its past, and by the product rule, these make up the whole:

$$P(o_1, \dots, o_T) = \prod_t P(o_t \mid o_1, \dots, o_{t-1})$$

## Explanation

Look at the suspicion in the first line. A single six hardly raises it, and a few in a row do. When the ordinary numbers come back, it falls slowly, because the loaded die shows them too. Nobody has written a rule such as "three sixes in five throws". It follows from the three tables.

The logarithms are around $-3500$, and `np.exp` makes 0 of both. Their difference is what counts: with a difference of 65, the two dice explain the throws $e^{65}$ times better. To compare fairly, one should add that the casino model has more numbers that can be fitted.

For more than half a century, this was how computers understood speech, with sounds as states. It is still used where the data are few and the states mean something: in the search for genes, for modes of a machine, for phases of sleep. With a normal distribution instead of the table `B`, the same loop works for numbers that are measured.

The last row of `states` is what one knows *now*. If one knows the whole sequence, one can say more about the earlier steps: that is the [backward pass](hmm-state-posteriors).

## Afterwards

<details>
<summary>Why does the forward algorithm not have to go through all sequences of states?</summary>

The future depends only on the current state. All paths that end in the same state can be added up into one number.

</details>

<details>
<summary>Why are the probabilities divided by their sum in each step?</summary>

They would shrink to 0 after a few hundred steps. The sums are kept: their logarithms add up to that of the whole sequence.

</details>

<details>
<summary>What does the row for step t tell, and what does it not yet know?</summary>

The probability of each state, given the symbols up to step $t$. It knows nothing of the later ones.

</details>
