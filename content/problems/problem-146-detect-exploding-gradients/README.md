---
name: problem-146-detect-exploding-gradients
title: What is too large for this run?
tags: [training, gradients]
difficulty: Intermediate
---

## Statement

A bad batch gives a gradient that is fifty times longer than usual, and one step ruins the model. Clipping at a fixed length helps, but which length? At the beginning of a run, a norm of 5 may be normal, and at the end, 0.2. A limit that fits the start sleeps through the end.

A better limit learns from the run itself. It keeps a running mean $m$ and a running variance $v$ of the *logarithm* of the norm, and asks of each new norm $g$ how unusual it is. Write the class `NormGuard(rate=0.05, limit=4.0, warmup=20)` with a single method, `check(norm)`, which returns `True` if the step should be skipped:

1. A norm that is not finite (`nan` or infinite) is always `True`, and changes nothing in the guard.
2. Let $x = \ln g$. As long as fewer than `warmup` normal norms have been seen, the answer is `False`. After that, it is `True` if $x > m + \text{limit} \cdot \sqrt v$. A norm for which the answer is `True` changes nothing in the guard.
3. A normal norm is learned. The very first one sets $m = x$ and $v = 0$. For each later one, with $r$ = `rate` and $\delta = x - m$ (with the old $m$):

$$m \leftarrow m + r\,\delta, \qquad v \leftarrow (1 - r)\,(v + r\,\delta^2)$$

### Example

The norm falls slowly from 5 to 0.2 with some noise. Two batches are bad: one with 40 times the normal length, and one with 10 times. The second one has a norm of 2.4, which would have been small at the start.

```python
rng = np.random.default_rng(0)
norms = np.geomspace(5, 0.2, 1000) * np.exp(rng.normal(0, 0.2, 1000))
norms[100] *= 40
norms[900] *= 10
guard = NormGuard()
print([i for i, g in enumerate(norms) if guard.check(g)], norms[900].round(1))
```

```text output
[100, 900] 2.4
```

### Rules

- `norm` is a float, 0 or larger. A norm of exactly 0 is not unusual, and is not learned: return `False`, and change nothing.
- `math.log` and `math.sqrt` are enough.

### Hints

<details>
<summary>Hint 1: what does the guard remember?</summary>

Three numbers: the mean, the variance, and how many normal norms it has seen.

</details>

<details>
<summary>Hint 2: first ask, then learn</summary>

A norm is judged with what was known before it. Only if it passes does it go into the mean and the variance.

</details>

## Theory

### Why the logarithm?

Norms change by factors, not by amounts. Twice as long and half as long are equally far from the usual, and on a logarithmic scale they are. The usual scatter of $\ln g$ also stays about the same during a run, while that of $g$ shrinks with it.

### Why the bad ones are not learned

If the guard learned from an outlier, its mean and above all its variance would jump, and the next bad batch would pass as normal. This is how [outliers hide themselves](math-outlier-detection). The price: if the norms really rise to a new level and stay there, the guard refuses them all, forever. A real program counts how many steps in a row were skipped, and stops the run when there are too many.

### What the formula computes

It is an exponential mean and the variance that belongs to it, without a list of old values. With $r = 0.05$, a value counts half after 14 steps. So the guard follows the slow fall of the norm, and does not run after a single step.

## Explanation

The order inside `check` is the whole task: not finite, not usual, learn. Whoever learns first and asks afterwards measures the outlier with a ruler that the outlier has already bent.

Skipping is one possible answer. Another is to [clip](dl-training-gradient-clipping) the gradient to the largest length that would have passed, $e^{m + 4\sqrt v}$. In large training runs, both are in use, and next to them a rule that goes back to the last checkpoint.

A bad batch is worth looking at. Write down which rows were in it. Often it is always the same broken file.

## Afterwards

<details>
<summary>Why is a fixed limit for the norm of the gradient not enough?</summary>

The usual length changes during a run, often by a factor of ten and more. A limit that fits the beginning lets everything pass at the end.

</details>

<details>
<summary>Why must a detector not learn from the values that it has flagged?</summary>

They would shift its idea of what is normal, above all the scatter, and the next bad value would pass.

</details>
