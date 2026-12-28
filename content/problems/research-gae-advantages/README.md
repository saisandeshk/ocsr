---
name: research-gae-advantages
title: Answers of different lengths, all at once
tags: [reinforcement-learning, alignment, batching]
difficulty: Intermediate
---

## Statement

For a single answer, [which word earned the reward](rl-alignment-generalized-advantage-estimation) is a short loop from the end to the start. A training step has 512 answers of different lengths, filled up on the right to the same width. The loop should go through all of them together. The trouble is where each one ends: the filler behind it must not leak into the sum, and it is the most common mistake in programs for this kind of training.

For $B$ answers in arrays of the width $T$, where answer $b$ has `lengths[b]` words:

$$\delta_t = r_t + \gamma V_{t+1} - V_t \qquad\qquad A_t = \delta_t + \gamma\lambda\, A_{t+1}$$

Behind the last word of an answer, $V$ and $A$ count as 0, if the answer has *ended*. If it was cut off at the longest allowed length, $V$ behind the last word is `last_values[b]`, a guess for the rest.

- `batch_gae(rewards, values, lengths, ended, last_values, gamma, lam)` returns the advantages, $(B, T)$, and 0 for all filler. `rewards` and `values` are $(B, T)$, `lengths`, `ended` and `last_values` are $(B,)$.
- `normalized(advantages, lengths)` brings the advantages of all *real* words of the batch to the mean 0 and the standard deviation 1, and leaves 0 for the filler. For a batch whose real advantages are all equal, the result is 0 everywhere.

### Example

Three answers. The second one has ended after two words, and the third was cut off.

```python
rewards = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 9.0], [0.0, 0.0, 0.0]])
values = np.array([[0.5, 0.6, 0.8], [0.2, 0.7, 9.0], [0.4, 0.5, 0.5]])
lengths, ended = np.array([3, 2, 3]), np.array([True, True, False])
last_values = np.array([0.0, 0.0, 0.6])
A = batch_gae(rewards, values, lengths, ended, last_values, gamma=1.0, lam=0.95)
print(A.round(3) + 0.0)
print(normalized(A, lengths).round(2) + 0.0)
```

```text output
[[0.47  0.39  0.2  ]
 [0.785 0.3   0.   ]
 [0.19  0.095 0.1  ]]
[[ 0.71  0.34 -0.54]
 [ 2.17 -0.08  0.  ]
 [-0.58 -1.02 -1.  ]]
```

### Rules

- Every length is between 1 and $T$.
- What stands in `rewards` and `values` behind an answer must not matter, even if it is `nan`. The same goes for `last_values[b]` of an answer that has ended.
- One loop over the $T$ columns is fine, but none over the $B$ rows. A test has 20,000 answers.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the value behind each word</summary>

For all words but the last one of each answer, it is the value one place to the right. What is it for the last one? `np.where` can put it there: the last word of answer $b$ stands at `lengths[b] - 1`.

</details>

<details>
<summary>Hint 2: starting again at every end</summary>

Go through the columns from the right, with one running number for each row. In a column that is filler for a row, this number has to stay 0.

</details>

<details>
<summary>Hint 3: a mean over the real words</summary>

`advantages[real]` with a boolean mask picks all real words of the batch as one long row. The mean and the spread come from there.

</details>

## Theory

### How filler leaks

Suppose that one forgets the lengths and runs the loop over the whole width. At the last real word, the program adds $\gamma V_{t+1}$ and $\gamma\lambda A_{t+1}$, both computed from filler. If the value model gives 0.3 for filler, every short answer gets 0.3 too much at its end, and it spreads backwards from there. Longer answers get less of it. So the model learns to write *short* answers, and everybody wonders why.

### Ended or cut off

An answer that has ended gets nothing more: the value behind it is 0. One that was cut off would have gone on. If one put 0 there, every answer at the limit would be punished at its last word for a missing reward that it never had a chance to get.

## Explanation

The advantages are brought to the same size in every batch so that the [step](rl-alignment-ppo-clipped-surrogate-objective) does not depend on the scale of the rewards. The mean and the spread have to be those of the real words. If the zeros of the filler are included, the result depends on how long the longest answer of the batch is.

The usual way in programs carries a mask along: `later = delta + gamma * lam * mask * later`. It is worth writing down once what the mask means at each place. The word that is multiplied by it is the *next* one.

Computing row by row would be easier to read and a hundred times slower, since the rows are what NumPy can do side by side.

## Afterwards

<details>
<summary>What goes wrong if the filler of a batch is not masked in generalized advantage estimation?</summary>

Values computed for filler flow into the advantages of the real words, the more, the shorter the answer. The model learns something about lengths that nobody wanted.

</details>

<details>
<summary>Over which words are advantages normalized in a batch?</summary>

Over the real ones only. With the zeros of the filler, mean and spread would depend on the longest answer.

</details>
