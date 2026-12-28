---
name: eval-auc-rank-statistic
title: The AUC without a curve
tags: [machine-learning, evaluation, sorting]
difficulty: Intermediate
---

## Statement

The [area under the ROC curve](evaluation-classification-metrics) has a meaning that needs no curve. Take one positive and one negative example at random. The AUC is the probability that the positive one has the higher score. If both have the same score, that counts as half a hit.

You could compare all pairs. With 100,000 positives and as many negatives there are ten billion of them. Sorting does it with one pass: give every example its *rank*, 1 for the lowest score, $N$ for the highest. With $R$ as the sum of the ranks of the $P$ positives, and $M$ negatives,

$$\text{AUC} = \frac{R - \frac{P(P+1)}{2}}{P \cdot M}$$

Examples with equal scores share their ranks: if two stand on the places 3 and 4, both get 3.5.

Write `auc_rank(scores, labels)`. Both have the shape $(N,)$, and the labels are 0 and 1. Return a `float`.

### Example

The positives have the ranks 2 and 4, so $R = 6$, and the AUC is $(6 - 3) / 4$. Counted by pairs, three of four are in the right order. In the second line, two scores are equal, and the pair counts one half.

```python
print(auc_rank(np.array([0.1, 0.4, 0.35, 0.8]), np.array([0, 0, 1, 1])))
print(auc_rank(np.array([0.1, 0.35, 0.35, 0.8]), np.array([0, 0, 1, 1])))
```

```text output
0.75
0.875
```

### Rules

- Raise a `ValueError` if the arrays have different lengths, if a label is neither 0 nor 1, or if one of the two classes is missing.
- Comparing all pairs is not allowed: 100,000 examples take less than a second and do not fill the memory.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: from the order to the ranks</summary>

`order = np.argsort(scores)` says who stands at each place. You want the opposite, the place of each one: `ranks[order] = 1, 2, 3, …`

</details>

<details>
<summary>Hint 2: equal scores</summary>

`np.unique` with `return_inverse` and `return_counts` puts equal scores into one group and counts it. If a group of $c$ comes after $b$ others, it stands on the places $b + 1$ to $b + c$. What is their mean?

</details>

<details>
<summary>Hint 3: why subtract P(P+1)/2</summary>

If the positives had the lowest scores of all, their ranks would be 1 to $P$. The sum of these is what $R$ has at least.

</details>

## Theory

### Why ranks count pairs

The rank of a positive example is the number of all examples with a lower score, plus 1. Among those are negatives, which are the pairs in the right order, and other positives. Add up over all positives: the lowest positive has no other positive below it, the next one has one, and so on, so the positives below each other and the ones for themselves give $1 + 2 + \dots + P$. Take this away, and what is left is the number of pairs in the right order. Divided by the number of all pairs, it is the AUC.

### What only the order knows

The scores themselves do not appear in the formula. You can square them, take their logarithm, or replace them by their ranks, and the AUC stays the same. So it says how well a model *sorts*, and nothing about whether its probabilities are right. A model that says 0.51 and 0.52 can have an AUC of 1.

## Explanation

`np.unique` sorts once, and everything else follows from its counts: the end of each group is the running sum, and the mean place in a group is its end minus half of its size plus one half. No loop is needed.

Without shared ranks, the result would depend on the order in which equal scores happen to stand. For a model with few different scores, such as a tree with four leaves, this can be a lot.

Statisticians know the number above the line as the Mann-Whitney $U$, from a test of whether one group has larger values than another. `scipy.stats.rankdata` gives the shared ranks, and `sklearn.metrics.roc_auc_score` the result.

## Afterwards

<details>
<summary>What does an AUC of 0.8 mean in words?</summary>

Take one positive and one negative example at random. With a probability of 0.8, the positive one has the higher score.

</details>

<details>
<summary>All scores of a model are halved. What happens to the AUC?</summary>

Nothing. Only the order counts. For the same reason, the AUC does not say whether the probabilities are right.

</details>
