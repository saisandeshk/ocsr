---
name: data-science-ordinal-target-encoding
title: A number for each category, without a look at the answer
tags: [features, data-leakage]
difficulty: Intermediate
---

## Statement

A column holds 5,000 zip codes. One column for each would be too many. *Target encoding* replaces the zip code by one number: the mean of the target over the rows with this zip code. That works well, and it has a trap. If a zip code appears once, the mean *is* the answer of that row. The model learns to trust this column, and in use it finds out that the column knows nothing.

The way out has two parts. Rare categories are pulled toward the mean of everybody: with $n$ rows whose targets add up to $s$, and the overall mean $\bar y$, the number is

$$\frac{s + m\,\bar y}{n + m}$$

as if $m$ average rows had been added. And a training row never sees its own answer: the rows are divided into folds, and the numbers for one fold come from the *other* folds only.

Write

- `encode(categories, y, asked, m)`: the number for each category in the array `asked`, learned from the rows `categories`, `y`. This is for new data.
- `encode_training(categories, y, fold, m)`: the numbers for the training rows themselves. `fold[i]` is the fold of row $i$.

### Example

2,000 rows with 1,000 categories, and a target that is pure chance. There is nothing to learn.

```python
rng = np.random.default_rng(0)
zips, y = np.arange(2000) % 1000, rng.random(2000)
naive = encode(zips, y, zips, m=0)
clean = encode_training(zips, y, fold=np.arange(2000) // 1000, m=0)
print(np.corrcoef(naive, y)[0, 1].round(2), np.corrcoef(clean, y)[0, 1].round(2))
```

```text output
0.7 -0.01
```

Encoded naively, a column without any information seems to explain half of the target.

### Rules

- A category in `asked` that was never seen gets the mean of all `y`.
- In `encode_training`, everything about the other folds is learned anew for each fold, the overall mean too.
- `m` is 0 or larger and need not be a whole number. All results are floats.

### Hints

<details>
<summary>Hint 1: the second function uses the first</summary>

For one fold, some rows ask and all others teach. Both groups are a mask.

</details>

<details>
<summary>Hint 2: sum and number for each category</summary>

A dictionary from the category to its number is enough. `np.unique` lists the categories, and `dict.get` has a place for the answer when nothing is found.

</details>

## Theory

### How much a row gives away

In a category with $n$ rows, the plain mean contains the row's own target with the weight $1/n$. For $n = 1$, it is the answer itself. For $n = 2$, as in the example, half of it. For $n = 1000$, it hardly matters. So the leak is worst exactly where the column has the least to say.

### Why pull toward the middle?

Three sales in one zip code, all of them successful: is the rate 100 %? Hardly. The formula mixes what this category says with what everybody says, with the weights $n$ and $m$. With $m = 10$, a category with ten rows counts half. That is a mean with a prior opinion, worth $m$ rows.

## Explanation

New rows get their numbers from *all* training rows, without folds: their answers were not used. So training rows and new rows are encoded in slightly different ways, on purpose.

Smoothing alone does not stop the leak. It makes it smaller, and the row's own answer is still in there.

`sklearn.preprocessing.TargetEncoder` does all of this. There, `fit_transform` uses folds and `fit` followed by `transform` does not. On the training rows, the two give different numbers, and only the first is right.

For few categories, [one column for each](math-one-hot-encoding) is simpler and leaks nothing.

## Afterwards

<details>
<summary>Why does target encoding leak if it is computed from all training rows?</summary>

The number of a category contains the row's own answer, with the weight 1/n. For rare categories, the column then tells the model what it should predict.

</details>

<details>
<summary>How is the leak avoided, and what about new data?</summary>

The number for a training row is computed from the other folds. New rows get theirs from all training rows, since their answers were never used.

</details>
