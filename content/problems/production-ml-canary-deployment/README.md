---
name: production-ml-canary-deployment
title: Safe enough to go on?
tags: [deployment, statistics]
difficulty: Intermediate
---

## Statement

The new model gets 5 % of the traffic, the old one the rest. After an hour, 9 of 500 answers of the new one were bad, and 150 of 9,500 of the old one. Is it safe to go on to 25 %? "The difference is not significant" is no answer: with few requests, *nothing* is significant, not even a disaster.

A good rule turns the question around. Before the start, one fixes a *margin*: how much worse may the new model be at most? Then one computes the 95 % interval for the difference of the two rates, and decides:

- `"back"`: the whole interval lies above 0. The new model is worse.
- `"go"`: the whole interval lies below the margin. Even in the worst case that fits the data, it is good enough.
- `"wait"`: neither. The data does not decide it yet.

Write `canary(bad_old, n_old, bad_new, n_new, margin)`, which returns one of the three words. With the rates $p = \text{bad}/n$, the interval is

$$(p_{\text{new}} - p_{\text{old}}) \pm 1.96 \sqrt{\frac{p_{\text{old}}(1 - p_{\text{old}})}{n_{\text{old}}} + \frac{p_{\text{new}}(1 - p_{\text{new}})}{n_{\text{new}}}}$$

### Example

The rates stay the same, 1.6 % and 1.8 %, and the margin is half a percentage point.

```python
for hours in (1, 10, 50):
    print(hours, canary(150 * hours, 9500 * hours, 9 * hours, 500 * hours, 0.005))
print(canary(150, 9500, 25, 500, 0.005))
```

```text output
1 wait
10 wait
50 go
back
```

### Rules

- If one of the two has no requests, the answer is `"wait"`.
- If both the condition for `"back"` and the one for `"go"` hold, the new model is worse, but by less than the margin. Then the answer is `"go"`: that is what the margin was for.
- Before each formula: a rate of exactly 0 or 1 would give a standard error of 0 and too much certainty. So count one bad and one good answer extra on each side: $p = (\text{bad} + 1)/(n + 2)$, and use this $p$ and $n + 2$ everywhere.
- The limits themselves do not count as "above" or "below".

### Hints

<details>
<summary>Hint 1: two numbers are enough</summary>

Compute the lower and the upper end of the interval. Each of the three answers is a question about these two.

</details>

<details>
<summary>Hint 2: which question first?</summary>

Look at the second rule: one of the two answers wins if both hold.

</details>

## Theory

### No evidence of harm is not evidence of no harm

A usual test asks: "can I show that the new model is worse?" If it cannot, that has two possible reasons: the model is fine, or there was too little data to see it. With the usual test, a team that measures badly gets every change through.

The rule here asks: "can I show that it is *not much* worse?" Now too little data means waiting. This is called a test of non-inferiority, and medicine uses it for the same reason: a new drug that is cheaper has to show that it does not work much worse.

### Where the margin comes from

It is not a question of statistics. How many more bad answers would you accept for a model that is better in other ways? That has to be written down before the numbers come in. Afterwards, every margin looks reasonable that happens to let the result through.

## Explanation

The extra bad and good answer (after Agresti and Caffo) matters exactly at the beginning. With 0 bad of 20, the plain formula says: "0 %, with certainty". With the correction, it is 4.5 % ± 8.7 points, and the answer is `"wait"`.

How long will it take? For the interval to become as narrow as the margin, the new model needs about $4 p (1-p) / \text{margin}^2$ requests, so 2,500 for the example, and several times that when it is really a bit worse. At 5 % of the traffic, that decides how long the canary has to run.

If the rule is asked every hour, it gets many chances to be wrong. A canary that is looked at all the time needs wider intervals: see [the next problem](production-ml-ab-testing-rollback).

## Afterwards

<details>
<summary>Why is "the difference is not significant" no reason to go on with a rollout?</summary>

With little data, no difference is significant, not even a large one. One has to show that the new version is at most a fixed margin worse, and wait until the data can show it.

</details>

<details>
<summary>When does one choose the margin, and why?</summary>

Before the data comes in. Afterwards, one is tempted to choose the margin that lets the result through.

</details>
