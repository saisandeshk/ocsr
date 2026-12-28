---
name: decision-tree-missing-value-split
title: A gap is an answer, too (splits with missing values)
tags: [decision-trees, missing-data, boosting]
difficulty: Intermediate
---

## Statement

"Is the income at most 40,000?" Some people have left the field empty. One can [fill the gap](math-missing-values) with the mean, and then they are answered as average people. But whoever does not tell the income may have a reason, and the reason may be what the tree is looking for.

XGBoost and LightGBM do not fill anything. For each threshold they try both ways: all gaps to the left, or all gaps to the right. The side with the larger gain is remembered as part of the question. Whoever has a gap later goes there.

- `split_with_gaps(x, labels)` returns the best question for one column as `(threshold, gaps_left, gain)`, or `None` if no question gains anything. `x` is $(N,)$ and holds `nan` for a gap, `labels` is $(N,)$. `gaps_left` is a `bool`.
- `goes_left(x, threshold, gaps_left)` applies the question to new values. It returns a boolean array, $(M,)$.

These questions are tried, in this order:

1. For each midpoint between neighbors among the different *known* values, from the lowest to the highest: first with the gaps on the left, then on the right.
2. At last, if there are gaps, the question "is there a value at all?" Its threshold is `np.inf`, and the gaps go right.

The starter brings `information_gain(parent, left, right)` along.

### Example

Loans, with the label 1 if they were not paid back. People with little money have trouble, and so have most of those who did not say.

```python
nan = np.nan
income = np.array([12, 15, 21, nan, 30, 38, nan, 45, 52, nan, 60, 75])
labels = np.array([1, 1, 1, 1, 0, 0, 1, 0, 0, 1, 0, 1])
threshold, gaps_left, gain = split_with_gaps(income, labels)
print(threshold, gaps_left, round(gain, 3))
print(goes_left(np.array([25.0, 26.0, nan]), threshold, gaps_left))
filled = np.where(np.isnan(income), np.nanmean(income), income)
threshold, _, gain = split_with_gaps(filled, labels)
print(threshold, round(gain, 3))
```

```text output
25.5 True 0.347
[ True False  True]
25.5 0.116
```

### Rules

- The gain is computed over *all* rows, those with a gap included.
- A later question only wins if it gains more than `1e-12` more than the best one so far. A gain below that counts as none.
- `goes_left` sends a known value left if it is at most the threshold. No warnings from NumPy.
- If all values are missing, return `None`. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: use the second function in the first</summary>

If `goes_left` exists, trying a question takes one line: which rows go left, and what does `information_gain` say about it?

</details>

<details>
<summary>Hint 2: comparing with nan</summary>

`np.nan <= 3` is `False`, and `np.nan <= np.inf` is, too. So the comparison sends all gaps to the right. What has to be added for `gaps_left`?

</details>

## Theory

### Why both ways are enough

One could let each row with a gap go its own way. For $m$ gaps, that are $2^m$ possibilities, and the best of them would look at the label of each row. For a new row with a gap, nobody knows the label. So the rule must be the same for all gaps, and there are only two of them.

### What the last question is for

If the gaps are the whole story, and the known values say nothing, then no threshold among the known values is right. The question "is there a value?" needs a border *behind* the largest value. With $\infty$ as the threshold, the ordinary rule works without a special case.

## Explanation

Filled with the mean, the gaps lie in the middle of the good customers, and the tree would need two more questions to cut them out. With the direction as part of the question, one is enough. This is a main reason why boosted trees do well on messy tables without any preparation.

The direction is learned from the training rows. If a column never had gaps there, there is nothing to learn from. scikit-learn's `HistGradientBoostingClassifier` then sends them to the side with more rows, and other programs have other customs. A gap in use gets an answer that nobody has checked.

The older way is that of C4.5: a row with a gap goes *both* ways, with weights in proportion to the known rows, and the gain is multiplied by the share of known rows. It assumes that a gap is an accident. The method here needs no such assumption, and it can be fooled in return: if the field was left empty for a technical reason in the training data, the tree believes in that reason forever.

## Afterwards

<details>
<summary>How does XGBoost decide where the rows with a missing value go?</summary>

For each threshold it tries both sides for all of them together, and keeps the one with the larger gain.

</details>

<details>
<summary>When is a missing value worth more than any value one could fill in?</summary>

When the reason for the gap has to do with the label. Filling in the mean hides it among average rows.

</details>

<details>
<summary>Why may the gaps not be divided row by row between the two sides?</summary>

The best division would use the labels. For a new row with a gap, there is no label to go by.

</details>
