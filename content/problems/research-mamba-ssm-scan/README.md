---
name: research-mamba-ssm-scan
title: "Mamba: a recurrence in a few rounds"
tags: [sequence-models, state-space, parallel, research-papers]
difficulty: Advanced
---

## Statement

A state that is carried from word to word looks like something that has to be computed one word after the other:

$$h_t = a_t\, h_{t-1} + u_t \qquad\qquad h_{-1} = 0$$

That was the trouble with recurrent networks: a graphics processor has thousands of arms and can use one. Without a nonlinear function in the recurrence there is a way out. Two steps in a row are a step again, so all words can work at the same time, and 1000 words are done in 10 rounds.

**One after the other.** `ssm_scan(a, b, x)` returns the list of all states for $u_t = b_t x_t$. `a` and `b` are numbers, or hold one number for each word.

**Two steps in one.** A step is a pair `(a, u)` and does $h \to a h + u$. `combine(first, second)` takes two pairs and returns the pair that does the first and then the second. The parts may be arrays. Then this happens element by element.

**All at once.** `scan_by_doubling(a, u)` returns all states for arrays of shape `(T, ...)`. It works like this for four words, where `0-2` stands for the steps 0 to 2 in one:

```text
start      0      1      2      3
round 1    0     0-1    1-2    2-3       combined with the neighbor
round 2    0     0-1    0-2    0-3       combined with the one 2 before
```

### Example

With $a = 1/2$, half of the state is lost with each word. Both ways give the same.

```python
print(ssm_scan(0.5, 1.0, [8.0, 0.0, 4.0, 0.0]))
print(scan_by_doubling(np.full(4, 0.5), np.array([8.0, 0.0, 4.0, 0.0])))
print(combine((0.5, 8.0), (0.5, 4.0)))
```

```text output
[8.0, 4.0, 6.0, 3.0]
[8. 4. 6. 3.]
(0.25, 8.0)
```

### Rules

- `scan_by_doubling` calls `combine` once for each round. For `T` words that is at most $\lceil \log_2 T \rceil$ times.
- `a` and `u` have the same shape. The text lies along the first axis, and everything behind it is a state of its own.
- The arrays that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: insert one into the other</summary>

After the first step the state is $a_1 h + u_1$. Put this into the second step and sort by $h$. What stands in front of $h$, and what is left?

</details>

<details>
<summary>Hint 2: who is done</summary>

In the round with distance `d`, position `t` is combined with position `t - d`. Which positions have no partner? What do they hold already?

</details>

<details>
<summary>Hint 3: at the end</summary>

At the end, the pair of position `t` stands for all steps from 0 to `t`, and the state before was 0. Which part of the pair is the result?

</details>

## Theory

### Why the order of combining is free

`combine` is associative: whether you put the first two of three steps together or the last two, the result is the same step, since in the end the same three functions are applied in the same order. So any grouping is allowed, and each round can double the length. After round $k$, position $t$ holds the last $2^k$ steps, or all of them if there are not as many.

This would not work with $h_t = \tanh(a h_{t-1} + u_t)$. Two such steps are not a step of the same kind.

## Explanation

In each round the slices `[:-d]` and `[d:]` pair every position with the one `d` before it. The first `d` positions have no partner and stay. The two new arrays are complete before anything is written back, so a round never sees half of its own results.

Doubling is quick but not thrifty. It does about $T \log_2 T$ combinations, while the loop does $T$. With two passes through a tree, up and down, about $2T$ are enough, and still only a few rounds are needed. It is an old idea for sums, known as a parallel prefix sum or scan, and it works for every operation that is associative.

While a model writes, there is one word after the other anyway, and the loop is the right way: each step costs the same, however long the text is. This is what state-space models have over attention, whose store grows with every word.

## Afterwards

<details>
<summary>Why can a linear recurrence be computed in parallel?</summary>

Two steps $h \to a h + u$ in a row are a step of the same form. Combining is associative, so each round can double the number of steps that are covered.

</details>

<details>
<summary>What is the pair for step (a1, u1) followed by step (a2, u2)?</summary>

$(a_2 a_1,\; a_2 u_1 + u_2)$.

</details>

<details>
<summary>How many rounds does the scan of 1000 words need?</summary>

10, since $2^{10} = 1024$.

</details>
