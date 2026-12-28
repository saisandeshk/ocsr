---
name: evaluation-classification-fbeta-score
title: When a miss is worse than a false alarm (F-beta)
tags: [evaluation, classification, decisions]
difficulty: Intermediate
---

## Statement

A test that looks for tumors should miss none, and a few false alarms are the price. A filter that deletes spam should delete no real mail, and may let some spam pass. [F1](evaluation-classification-metrics) treats both mistakes alike and suits neither. $F_\beta$ has a knob. Recall counts $\beta$ times as much as precision:

$$F_\beta = \frac{(1 + \beta^2)\, P \cdot R}{\beta^2 P + R}$$

- `f_beta(labels, predictions, beta)` returns it as a `float`. Both arrays are $(N,)$ with 0 and 1.
- `best_cut(labels, scores, beta)` returns the pair `(threshold, value)`: the threshold for the scores, $(N,)$, at which $F_\beta$ is largest, and this value.

The starter brings `optimize_threshold(labels, scores, metric_fn)` along. It tries every different score as a threshold and returns `(threshold, value)` for the one at which `metric_fn(labels, predictions)` is largest.

### Example

A model with mediocre scores. The larger $\beta$, the lower the threshold, and the more is found.

```python
rng = np.random.default_rng(0)
labels = (rng.random(1000) < 0.1).astype(int)
scores = rng.normal(size=1000) + 1.5 * labels
for beta in (0.25, 1.0, 4.0):
    cut, value = best_cut(labels, scores, beta)
    alarms = scores >= cut
    found, false = alarms[labels == 1].sum(), alarms[labels == 0].sum()
    print(beta, "cut", round(cut, 2), "value", round(value, 2), end="  ")
    print("found", found, "missed", labels.sum() - found, "false alarms", false)
```

```text output
0.25 cut 2.88 value 0.73  found 12 missed 77 false alarms 0
1.0 cut 1.7 value 0.52  found 45 missed 44 false alarms 38
4.0 cut -0.01 value 0.75  found 86 missed 3 false alarms 448
```

### Rules

- If there is not a single hit, the result is 0, without a warning. This holds also if there are no positive labels at all.
- `beta` is above 0, otherwise `f_beta` raises a `ValueError`.
- Of several equally good thresholds, `best_cut` returns the lowest, as `optimize_threshold` does.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: without precision and recall</summary>

Put $P = \frac{TP}{TP + FP}$ and $R = \frac{TP}{TP + FN}$ into the formula and simplify. A fraction with only counts remains, and one division instead of three.

</details>

<details>
<summary>Hint 2: a function with two arguments</summary>

`optimize_threshold` calls its function with `labels` and `predictions` only. How do you make such a function out of `f_beta` and a fixed `beta`?

</details>

## Theory

### What the square of beta means

Written with counts:

$$F_\beta = \frac{(1 + \beta^2)\, TP}{(1 + \beta^2)\, TP + \beta^2\, FN + FP}$$

In the denominator, a miss counts $\beta^2$ times as much as a false alarm. So $\beta = 2$ means: one miss is as bad as four false alarms. Whoever knows what the two mistakes cost can work out $\beta$ from that, as the root of the ratio.

### Why the threshold moves

A lower threshold finds more, and brings more false alarms with it. It pays to go on as long as the additional rows contain enough real cases. There is a rule for how many are enough: at the best threshold, the probability of a real case is $\frac{F^*}{1 + \beta^2}$, where $F^*$ is the best value that can be reached. For F1 it is half of the best F1. So the best threshold is nearly always *below* a probability of one half.

## Explanation

The version with counts is shorter and has only one place where it can divide by 0. With precision and recall one needs three checks, and in each of them it is unclear what the value should be.

$F_\beta$ ignores the rows that were rightly left in peace. That is what one wants for a search in which nearly everything is irrelevant. It also means that the value depends on how frequent the positive cases are. The same model gets a lower $F_\beta$ on a test set with fewer of them. So do not compare values from different test sets.

If you know the costs in euros, use [them](evaluation-cost-sensitive-error) and not $F_\beta$. It is a way out for cases in which one can say "misses are worse" and not how much.

The threshold has been chosen on the same rows on which the value is reported here. That is too good, as with every choice. Choose on one part of the rows and measure on another.

## Afterwards

<details>
<summary>What does beta = 2 say about misses and false alarms?</summary>

One miss counts as much as four false alarms. It is the square of beta that appears with the counts.

</details>

<details>
<summary>Why may one not compare F-scores from two test sets?</summary>

They depend on how frequent the positive cases are. With fewer of them, the same model gets a lower value.

</details>

<details>
<summary>Where does the best threshold for F1 lie, measured as a probability?</summary>

At half of the best F1 that can be reached, so nearly always below one half.

</details>
