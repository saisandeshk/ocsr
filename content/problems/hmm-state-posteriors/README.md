---
name: hmm-state-posteriors
title: With hindsight, one knows better (forward-backward)
tags: [probability, sequences]
difficulty: Advanced
---

## Statement

The [forward pass](hmm-forward-likelihood) says after each throw how suspicious the die is, from what was seen *so far*. When three sixes follow, one also thinks differently about the throws before. With the whole sequence at hand, the question is: how probable was state $k$ at step $t$, given *all* symbols? For this, a second pass goes through the sequence from right to left.

The forward pass gives $f_t$, $(K,)$, the probabilities given the symbols up to step $t$. The backward pass gives $b_t$, $(K,)$: how well each state at step $t$ explains the symbols *after* it. At the end there is nothing to explain, so $b_T = 1$ for every state. Before that,

$$b_{t,i} = \sum_j A_{ij}\, B_{j\, o_{t+1}}\, b_{t+1, j}$$

The answer for step $t$ is the product $f_{t,k}\, b_{t,k}$, divided by its sum over the states.

- `backward(A, B, symbols)` returns the $b_t$ as a table $(T, K)$, with each row divided by its sum.
- `posteriors(pi, A, B, symbols)` returns the probability of each state at each step, given all symbols, $(T, K)$.

`forward(pi, A, B, symbols)` is there for you. It returns the pair `(states, log_likelihood)`, where `states` holds the $f_t$. The tables are those of the last problem: `pi` $(K,)$, `A` $(K, K)$ from row to column, `B` $(K, M)$, and `symbols` $(T,)$.

### Example

The casino again: the suspicion after each throw, and the one with hindsight. Then a warning. For three states, take the most probable state of each step. Is that a possible path?

```python
pi, A = np.array([0.5, 0.5]), np.array([[0.95, 0.05], [0.1, 0.9]])
B = np.array([[1 / 6] * 6, [0.1] * 5 + [0.5]])
throws = np.array([1, 3, 2, 6, 6, 5, 6, 6, 6, 2, 4, 1]) - 1
print(forward(pi, A, B, throws)[0][:, 1].round(2))
print(posteriors(pi, A, B, throws)[:, 1].round(2))

pi = np.array([0.4, 0.3, 0.3])
A = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 0, 1.0]])
blind = np.ones((3, 1))
p = posteriors(pi, A, blind, np.array([0, 0]))
print(p, p.argmax(axis=1), "from 0 to 2:", A[0, 2])
```

```text output
[0.38 0.26 0.18 0.44 0.69 0.51 0.74 0.86 0.92 0.74 0.56 0.4 ]
[0.55 0.58 0.65 0.81 0.86 0.85 0.88 0.87 0.8  0.57 0.46 0.4 ]
[[0.4 0.3 0.3]
 [0.4 0.  0.6]] [0 2] from 0 to 2: 0.0
```

### Rules

- The sequence has at least one symbol, and its probability is above 0.
- It must work for 10,000 steps, so neither pass may shrink to 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which axis is summed over?</summary>

In the forward pass, one adds over the *old* states: `p @ A`. Here one adds over the *next* ones. On which side of `A` does the vector stand now?

</details>

<details>
<summary>Hint 2: may one divide?</summary>

Each row may be multiplied by any positive number, because the final rows are divided by their sum anyway. So divide each $b_t$ by its sum as soon as you have it.

</details>

## Theory

### Why the product is right

Split all symbols at step $t$ into the past, $o_1, \dots, o_t$, and the future. If the state at $t$ is known, the past and the future have nothing more to do with each other. So

$$P(s_t = k,\ \text{all}) = P(s_t = k,\ \text{past}) \cdot P(\text{future} \mid s_t = k)$$

The first factor is proportional to $f_{t,k}$, the second one is $b_{t,k}$. For the backward pass, look one step ahead: from state $i$ one goes to some $j$, there the symbol $o_{t+1}$ is seen, and the rest is explained by $b_{t+1,j}$.

### Two different questions

The most probable state for each step makes the *number of right steps* as large as possible. The [Viterbi path](hmm-viterbi-path) is the story that is most probable *as a whole*. In the small example, state 0 is the best guess for the first step, with 0.4. For the second step it is state 2, with 0.6, since states 1 and 2 both lead there. Each guess is right by itself, and one cannot get from 0 to 2. If the answer must be a possible path, take Viterbi. If each step counts on its own, take this.

## Explanation

With hindsight, the suspicion is already high at the first six, when the forward pass has hardly noticed anything, and it covers the 5 in between. The last value is the same in both lines: at the end there is no hindsight yet.

The pass from left to right is called *filtering*, and it is the only one possible while the data still come in. The one with both is called *smoothing*. For measured positions with normal noise, the same two passes are the Kalman filter and the smoother that belongs to it.

These probabilities are also what one needs to *learn* the three tables. Count for each state how often it occurred, how often it was followed by which other, and which symbols it showed, with every step weighted by its probability. Then compute the tables from these counts and begin again. That is [EM](unsupervised-em-algorithm), and here it has the name Baum-Welch.

Networks that read a text in [both directions](seq-rnn-bidirectional) have the same reason: what a word means is often clear only afterwards.

## Afterwards

<details>
<summary>What does the backward pass compute for each state at step t?</summary>

How probable the symbols after step $t$ are if one is in this state at step $t$.

</details>

<details>
<summary>Why can the most probable states of all steps together be an impossible path?</summary>

Each is chosen for itself. Whether one can get from one to the next is not asked.

</details>

<details>
<summary>When is only the forward pass possible?</summary>

While the data are still coming in. The later symbols are not known yet.

</details>
