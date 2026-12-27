---
name: math-data-leakage
title: Too good to be true
tags: [machine-learning, data-leakage, evaluation]
difficulty: Intermediate
---

## Statement

A model predicts with 99.8% which patients will be operated on. One of its columns is called `anesthetist_id`. It is only filled in when there is an operation. In the hospital, where the prediction is needed *before*, the column is empty, and the model is worth nothing.

A column that gives the answer away stands out: it can sort the cases almost perfectly *all by itself*. No honest single column does that for a hard question. So test each column alone.

Write `suspicious(X, y, limit=0.98)`. `X` is a table $(N, D)$, `y` holds 0 and 1. For each column, take its values as if they were the scores of a model and compute the [AUC](eval-auc-rank-statistic). A column can also point the other way: a low value for a yes. So take the larger one of the AUC and 1 minus the AUC as the *strength* of the column.

Return the numbers of the columns whose strength is at least `limit`, the strongest first, and among equally strong ones the lower number first.

The starter brings `auc_rank(scores, labels)` along.

### Example

Column 0 is a real sign, with overlap. Column 1 was filled in afterwards. Column 2 is the same turned around. Column 3 is a running number.

```python
rng = np.random.default_rng(0)
y = np.array([0, 1] * 50)
X = np.column_stack([y + rng.normal(size=100), y * 7, 1 - y, np.arange(100)])
print(suspicious(X, y))
print(suspicious(X, y, limit=0.6))
```

```text output
[1, 2]
[1, 2, 0]
```

### Rules

- A missing value, `nan`, can give the answer away too: a column that is filled only in one of the two cases. For the AUC, take `nan` as lower than every number.
- Return a list of plain whole numbers.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: the strength of a column</summary>

An AUC of 0.02 sorts as well as one of 0.98, only the other way round. What does a column with an AUC of 0.5 tell you?

</details>

<details>
<summary>Hint 2: gaps</summary>

`-np.inf` is lower than every number. With `np.where` you can put it in the place of the gaps, in a copy.

</details>

<details>
<summary>Hint 3: two orders</summary>

Sort the numbers of the columns by a key with two parts: the strength, falling, and the number, rising.

</details>

## Theory

### How the answer gets into the data

Three ways are common. A column is filled in *after* the event, like the one above. A step learned something from all rows, the test rows included, such as a [scaling](evaluation-standard-scaler-no-leakage) or a choice of features. Or the same case stands in the training and in the test, perhaps as a second photograph of the same person.

This function finds the first kind. For the others, one has to look at the program and not at the table.

### What the check cannot see

A column may leak a little and not stand out: an AUC of 0.9 by itself, where 0.7 would be plausible. Two columns may give the answer away only together. So the most important question is not a calculation: *would I know this value at the moment at which the prediction is needed?* Ask it for each column, and the person who enters the data knows the answer.

## Explanation

The AUC looks only at the order. So it finds a column no matter whether it is linear, and needs no scaling. A correlation would miss a column such as "0 for no, and any large number for yes", whose large numbers differ widely.

With `nan` as the lowest value, "filled or not" becomes part of the order. A column that is empty for every no has a strength of 1.

A running number can leak, too. If the table was put together from two files, first all the yes and then all the no, the row number is a perfect feature. In the example, the two alternate, and it says nothing.

A result that is much better than everybody expected is a mistake until it has been explained. This rule has saved more projects than any test.

## Afterwards

<details>
<summary>What is data leakage?</summary>

The model learns from something that it will not have when it is used, or the test has taken part in the training. The result looks excellent and does not hold.

</details>

<details>
<summary>Which question do you ask about each column to find leaks?</summary>

Would I know this value at the moment at which the prediction is needed?

</details>
