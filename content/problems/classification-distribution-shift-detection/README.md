---
name: classification-distribution-shift-detection
title: Can a classifier tell them apart?
tags: [drift, evaluation]
difficulty: Advanced
---

## Statement

You check each input column of a model by itself, and none of them has moved. Yet something has: distance and price used to rise together, and since yesterday they do not. No look at a single column can show that. But there is a trick that finds any change that a model can see. Put the old rows and the new rows into one table, write 0 behind the old ones and 1 behind the new ones, and train a classifier to tell them apart. If it can do that on rows that it has not seen, there is a difference. If it is no better than a coin, there is none that it could find.

Write `shift_score(old, new, fit, rng)`. `old` has the shape $(N, D)$ and `new` $(M, D)$. `fit(X, y)` trains a classifier and returns a function that gives a score for each row, larger for class 1. Do this:

1. Put both together, with the labels 0 and 1, shuffle the rows, and cut them in the middle.
2. Fit on the first half, and compute the scores of the second half.
3. Return the *AUC* of these scores: the share of all pairs of one new and one old row in which the new row has the higher score. A tie counts half.

0.5 means "cannot tell them apart", and 1.0 "always".

### Example

In both tables, each column by itself is a standard normal. Only in the old one, the two columns belong together.

```python
rng = np.random.default_rng(0)
a, b, c = rng.normal(size=(3, 1000))
old = np.stack([a, 0.8 * a + 0.6 * b], axis=1)
new, same = rng.normal(size=(1000, 2)), np.stack([c, 0.8 * c + 0.6 * a], axis=1)
print(old.std(axis=0).round(2), new.std(axis=0).round(2))
print(round(shift_score(old, new, fit_curved, rng), 2))
print(round(shift_score(old, same, fit_curved, rng), 2))
```

```text output
[0.98 1.02] [0.99 1.  ]
0.77
0.54
```

### Rules

- Shuffle with `rng.permutation`. If the number of rows is odd, the second half has one more.
- The AUC is computed on the second half only, and in both halves there are always rows of both kinds.
- The AUC needs no loop over the pairs. A table of all pairs is fine.
- `fit_curved(X, y)` in the starter is a logistic regression that also sees all products of two columns.

### Hints

<details>
<summary>Hint 1: one table, one order</summary>

`np.vstack` and `np.concatenate` make the table and the labels. The shuffled order has to be the same for both.

</details>

<details>
<summary>Hint 2: all pairs at once</summary>

With the scores `s1` of the new rows and `s0` of the old ones, `s1[:, None] - s0[None, :]` holds the difference of every pair. How many are positive, and how many are 0?

</details>

## Theory

### Why the second half?

A classifier with enough freedom can tell *any* two sets of rows apart if it may learn them by heart. That says nothing. If it finds a rule that also holds on rows it has never seen, the rule is about the two sources and not about these rows.

### What the number means

The AUC is the probability that a random new row looks "newer" than a random old one. If both come from the same source, all orders are equally likely, and it is 1/2, whatever the classifier does. So one has a clear zero, which a drift measure such as the PSI does not have.

By chance, it still wobbles around 0.5. With 500 rows of each kind in the test half, the standard deviation is about 0.018. So the 0.54 of the example is chance at its edge, and 0.60 would be news.

## Explanation

The method is called a *classifier two-sample test*, or a domain classifier. It is only as good as the classifier. A straight one, without the products, would find nothing in the example: it would say 0.5, because the difference sits in how two columns go together.

It gives a bonus that no single number has: ask the classifier which rows look newest, or which features it used. Then you see *what* has changed.

In pictures, it often finds something harmless: a new camera, another JPEG quality. The two sets are perfectly separable, and the model works as before. As always, a change of the inputs is a reason to look, not a verdict.

## Afterwards

<details>
<summary>How can a classifier show that two sets of rows differ?</summary>

Label them 0 and 1, train on one half and measure on the other. If it tells them apart better than a coin, they differ in something that the classifier can see.

</details>

<details>
<summary>What does this find that a check of each column does not?</summary>

Changes in how the columns belong together, while each one by itself keeps its distribution.

</details>
