---
name: hmm-viterbi-path
title: The best path of 2^300, found in a moment (Viterbi)
tags: [probability, sequences, dynamic-programming]
difficulty: Intermediate
---

## Statement

A casino changes between a fair die and a loaded one, as in the [last problem](hmm-forward-likelihood). Now you have the list of 300 throws, and want the most probable story: at which throws was the loaded die on the table? There are $2^{300}$ stories, and each has a probability. The *Viterbi algorithm* finds the best one while it reads the list once.

The probability of a path of states $s$ together with the symbols $o$ is

$$\pi_{s_1} B_{s_1 o_1} \prod_{t=2}^{T} A_{s_{t-1} s_t}\, B_{s_t o_t}$$

For each step $t$ and each state $j$, keep the logarithm of the best path that *ends* in $j$ at this step, and where it came from:

$$v_{1j} = \ln \pi_j + \ln B_{j o_1}, \qquad v_{tj} = \max_i \left( v_{t-1,i} + \ln A_{ij} \right) + \ln B_{j o_t}$$

At the end, take the best last state and walk back.

Write `viterbi(pi, A, B, symbols)`. `pi` is $(K,)$, `A` is $(K, K)$ from row to column, `B` is $(K, M)$, and `symbols` is $(T,)$ with whole numbers. Return the pair `(path, log_probability)`: the states, $(T,)$, whole numbers, and the logarithm of the formula above for this path, as a `float`.

### Example

First, two short lists. A single six does not make a loaded die, and five in a row do. Then 300 throws, for which we know the truth. The first 75 are shown, with the loaded die as `L`: the truth above, the path below.

```python
pi, A = np.array([0.95, 0.05]), np.array([[0.95, 0.05], [0.1, 0.9]])
B = np.array([[1 / 6] * 6, [0.1] * 5 + [0.5]])
for throws in ([1, 2, 6, 3, 1, 4], [1, 2, 4, 6, 6, 6, 6, 6]):
    path, score = viterbi(pi, A, B, np.array(throws) - 1)
    print(throws, path, round(score, 2))

rng, die, truth, long = np.random.default_rng(3), 0, [], []
for _ in range(300):
    die = int(rng.choice(2, p=A[die]))
    truth.append(die)
    long.append(int(rng.choice(6, p=B[die])))
path, _ = viterbi(pi, A, B, np.array(long))
for states in (truth, path):
    print("".join(".L"[s] for s in states[:75]))
print((path == truth).mean().round(2))
```

```text output
[1, 2, 6, 3, 1, 4] [0 0 0 0 0 0] -11.06
[1, 2, 4, 6, 6, 6, 6, 6] [0 0 0 1 1 1 1 1] -12.41
..................................LLL.....LLLLLLLLLL.......................
..................................LLLLLLLLLLLLLL...........................
0.8
```

### Rules

- Probabilities can be 0. Their logarithm is $-\infty$, and there is no warning from NumPy. At least one path is possible.
- Of several equally good states, take the one with the smallest number: at the end, and at each step back.
- It must work for 10,000 steps.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a table for the step</summary>

`v[:, None] + log_A` has the shape $(K, K)$: in row $i$ and column $j$ stands the value of the best path to $i$, continued to $j$. Over which axis do you take the maximum?

</details>

<details>
<summary>Hint 2: remember where it came from</summary>

`argmax` over the same axis gives, for each state $j$, the best state before it. Keep one such row for each step. On the way back, `state = came_from[t][state]`.

</details>

<details>
<summary>Hint 3: logarithms of 0</summary>

`with np.errstate(divide="ignore"):` keeps NumPy quiet while the logarithms are taken.

</details>

## Theory

### Why one path for each state is enough

Suppose the best path of all goes through state $i$ at step $t$. Then its first part must be the best way to get to $i$ at step $t$. If there were a better one, one could exchange it, and the whole path would get better, since the rest does not depend on how one got to $i$. So for each state only the best way so far has to be remembered, and all others can be forgotten. This principle is called *dynamic programming*.

It is the forward algorithm with one change: where that one *adds* the paths that meet in a state, this one takes the *largest*. That is why logarithms alone are enough here. The logarithm of a product is a sum, and the largest of some numbers also has the largest logarithm.

### What the answer means

It is the single most probable story as a whole. That is not the same as asking for each step which state is more probable. A single step in the middle of the path can well be doubtful, and the [next problem](hmm-state-posteriors) shows how far apart the two answers can be.

## Explanation

The path is smoother than the truth. It closes a gap of five throws, and short visits of the loaded die would be missing altogether. Two exchanges cost $\ln 0.05 + \ln 0.1 = -5.3$, and each six wins back only $\ln \frac{0.5}{1/6} = 1.1$. So about five sixes in short order are needed before it pays to change to the loaded die and back. This is no fault. With so little evidence, "nothing happened" is the better story.

The common mistake is to forget the way back and to return the best state of each step instead: `v.argmax(axis=1)`. These states do not belong to one path. Each says where the best path *up to there* ends.

The method was invented in 1967 by Andrew Viterbi for the decoding of radio signals. It sits in every mobile phone. In language, it found the most probable sequence of words or of parts of speech for decades. The [beam search](txf-lm-beam-search-decoding) of today's models is a relative that must do without the guarantee: the next word there depends on *all* words before it, and not on a state that could be compared.

## Afterwards

<details>
<summary>What does the Viterbi algorithm remember in each step?</summary>

For each state the best path that ends there: its value, and from which state it came.

</details>

<details>
<summary>By what does it differ from the forward algorithm?</summary>

Where paths meet, it takes the largest and not the sum.

</details>

<details>
<summary>Why does it not work for a language model that looks at the whole text before a word?</summary>

There is no small state on which the future depends. Two beginnings with the same last word cannot be replaced by the better one.

</details>
