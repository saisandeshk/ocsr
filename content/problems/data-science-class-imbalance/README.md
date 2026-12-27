---
name: data-science-class-imbalance
title: Make it rare again
tags: [classification, probability, sampling]
difficulty: Intermediate
---

## Statement

One ad in a thousand is clicked. A day has a billion rows, and nearly all of them say the same: "shown, not clicked". So one trains on all clicks and on a small random part of the rest. That is a hundred times faster, and the model ranks the ads as well as before. But its probabilities are wrong: in the world that it has seen, clicks are common.

Write

- `thin_out(y, keep, rng)`: the indices of the rows to train on, in increasing order. Every row with $y = 1$ stays. Each row with $y = 0$ stays with the probability `keep`, independently of the others.
- `make_rare(p, keep)`: the probabilities `p` of a model that was trained on such rows, turned into those of the real world.

For the second one, look at the *odds*, the positives per negative. If only every fiftieth negative stays, the odds are 50 times too high. Correct them, and go back to a probability $p = \text{odds} / (1 + \text{odds})$.

### Example

```python
y = (np.random.default_rng(0).random(100_000) < 0.01).astype(int)
rows = thin_out(y, 0.02, np.random.default_rng(1))
print(len(rows), y.mean().round(4), y[rows].mean().round(4))
print(make_rare(np.array([0.1, 0.5, 0.9]), 0.02).round(4))
```

```text output
2996 0.0099 0.3294
[0.0022 0.0196 0.1525]
```

A model that says "50 %" after this diet means 2 %.

### Rules

- `y` holds 0 and 1. `keep` is above 0 and at most 1. With 1, nothing changes in either function.
- `make_rare` leaves 0 and 1 as they are, and gives no warnings.
- All randomness comes from `rng`. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: who may stay?</summary>

Draw one random number for each row. A row stays if it is positive, *or* if its number is below `keep`.

</details>

<details>
<summary>Hint 2: odds, there and back</summary>

$p / (1 - p)$ are the odds, but for $p = 1$ this divides by 0. Put it into the formula on paper first and simplify the fraction. What is left has no such trouble.

</details>

## Theory

### Why only the odds change

Take all rows that look alike, that is, with the same features $x$. Among them are $a$ positives and $b$ negatives, so the true probability is $p = a/(a+b)$ and the odds are $a/b$. After thinning out, there are $a$ positives and about $k\,b$ negatives left, where $k$ is `keep`. The odds are now $a / (k b)$, for every $x$ by the same factor $1/k$. So

$$\frac{p}{1-p} = k \cdot \frac{p_s}{1 - p_s} \quad\Longrightarrow\quad p = \frac{k\,p_s}{k\,p_s + 1 - p_s}$$

where $p_s$ is what the model says. The features do not appear in it. That is why one formula mends every prediction.

### What stays right without it

The formula always turns a larger number into a larger one. So the order of the rows does not change, and neither does anything that looks only at the order, such as the AUC. What changes is everything that uses the number itself: an expected income, a limit such as "act above 5 %", the log loss.

## Explanation

The same correction serves for class weights. Giving each positive the weight $w$ changes the odds by the factor $w$, as if there were $w$ times as many of them.

Why throw rows away at all? Often it is enough to leave the data alone and [move the limit](evaluation-threshold-optimization). Thinning out pays when there are so many boring rows that training takes too long. It does cost something: the negatives that were thrown away knew something about unusual cases.

Never thin out the validation rows. They have to look like the real world, or the score says nothing about it.

## Afterwards

<details>
<summary>You trained on all positives and on 1 % of the negatives. The model says 50 %. What is the real probability?</summary>

About 1 %. The odds of 1 have to be multiplied by 0.01, which gives $0.01 / 1.01$.

</details>

<details>
<summary>Which measures stay the same if you thin out the negatives in training and do not correct the probabilities?</summary>

Those that look only at the order of the rows, such as the AUC. Everything that uses the probability itself is wrong: log loss, expected costs, a fixed limit.

</details>
