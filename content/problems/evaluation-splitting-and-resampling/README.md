---
name: evaluation-splitting-and-resampling
title: Every row is tested exactly once (k-fold)
tags: [validation, cross-validation]
difficulty: Beginner
---

## Statement

A model is only worth what it can do on rows that it has not seen. So one holds some rows back. With 100 rows and 20 of them held back, the score depends a lot on which 20 those are. Cross-validation takes turns: the rows are dealt into $k$ parts, and each part is held back once, while the model learns from the others. In the end, every row was tested, by a model that did not know it.

- `train_test_split(input, labels, test_size, seed=None)` holds back a share `test_size` of the rows. It returns four arrays: training rows, test rows, training labels, test labels.
- `k_fold_split(n_samples, k, seed=None)` returns a list of `k` pairs `(training rows, test rows)`. Here the rows are only given by their numbers from 0 to `n_samples - 1`, as arrays.

Both shuffle first, since data often comes sorted, all of one kind and then all of the other. Take `np.random.default_rng(seed).permutation(n)` for this.

### Example

Seven rows in three parts, the first of which is one larger. In the second split, the labels say to which row they belong.

```python
for train, test in k_fold_split(7, 3, seed=0):
    print(train, test)
X = np.arange(5)[:, None] * 10
parts = train_test_split(X, np.arange(5), test_size=0.4, seed=1)
print([part.ravel().tolist() for part in parts])
```

```text output
[6 5 0 1] [2 4 3]
[2 4 3 0 1] [6 5]
[2 4 3 6 5] [0 1]
[[10, 20, 30], [40, 0], [1, 2, 3], [4, 0]]
```

### Rules

- The test rows of `train_test_split` are the first `round(n * test_size)` of the shuffled ones, and all others are training rows, in their shuffled order.
- For `k_fold_split`, the shuffled rows are cut into `k` pieces one after the other. If they cannot be equally long, the first ones have one row more. The training rows are the other pieces in their order.
- If `k` is below 2 or above `n_samples`, raise a `ValueError`.
- The arrays that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: shuffle numbers, not rows</summary>

If you shuffle the rows and the labels separately, they no longer belong together. What can you shuffle once and then use for both?

</details>

<details>
<summary>Hint 2: pieces of nearly the same length</summary>

`np.split` insists on equal pieces. It has a sister that does not.

</details>

## Explanation

Only row numbers are shuffled. The same numbers then pick from `input` and from `labels`, so each row keeps its label. When the two are shuffled one by one, nothing crashes, and the model learns noise.

The mean of the $k$ scores is a calmer number than a single one, because it rests on all rows. How far the $k$ scores lie apart also says something: a model with the scores 0.9, 0.5, 0.9 is not one with three times 0.77. The scores are not independent, though, since the training sets share most of their rows, and this makes the usual [confidence interval](eval-corrected-resampled-t) too narrow.

A larger $k$ leaves more rows for training and costs more. 5 and 10 are common.

Shuffling is right if the rows have nothing to do with each other. It is wrong if several rows belong to one person, where [groups have to stay together](data-science-data-splits), and wrong for data in time, where the test has to lie in the future. If a class is rare, one deals [each class for itself](evaluation-model-selection-class-imbalance).

scikit-learn's `KFold` does not shuffle unless you ask for it with `shuffle=True`. On sorted data, that has surprised many people.

## Afterwards

<details>
<summary>How does k-fold cross-validation work?</summary>

The rows are dealt into k parts. Each part is the test set once, for a model that learned from the others. The score is the mean.

</details>

<details>
<summary>When is it wrong to shuffle the rows before splitting?</summary>

If several rows belong together, such as those of one patient, and if they have an order in time.

</details>
