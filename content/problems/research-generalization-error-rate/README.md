---
name: research-generalization-error-rate
title: It knows the list by heart
tags: [generalization, evaluation]
difficulty: Beginner
---

## Statement

A model without a single mistake on its training rows: is it good? The simplest model that manages this does nothing at all. It keeps the list of the training rows, and for a new row, it looks up the one that is nearest and repeats its label. On the training rows, it is always right, even if the labels are pure chance.

Write

- `nearest_label(X, y, asked)`: for each row in `asked`, the label of the row in `X` with the smallest Euclidean distance. `X` has the shape $(N, D)$, `y` $(N,)$, and `asked` $(M, D)$.
- `generalization_gap(X, y, X_new, y_new)`: the error rate of this model on new rows, minus its error rate on the training rows. An error rate is the share of wrong labels.

### Example

Two groups of points, once with their true labels, and once with labels from a coin.

```python
rng = np.random.default_rng(0)
true, true_new = rng.integers(0, 2, (2, 1000))
X, X_new = (rng.normal(size=(1000, 2)) + 4 * t[:, None] for t in (true, true_new))
coin, coin_new = rng.integers(0, 2, (2, 1000))
for y, y_new in ((true, true_new), (coin, coin_new)):
    training = (nearest_label(X, y, X) != y).mean()
    print(training, generalization_gap(X, y, X_new, y_new))
```

```text output
0.0 0.003
0.0 0.479
```

Both models are perfect on what they know. Only one of them has learned something.

### Rules

- Of several rows with the same distance, the first one counts.
- No loop over the rows of `asked`. A table of all distances is fine.
- The gap is a float, and nothing is changed.

### Hints

<details>
<summary>Hint 1: all distances at once</summary>

`asked[:, None, :] - X[None, :, :]` has the shape $(M, N, D)$. What is left to do to get the distances? And is the root needed, if only the smallest one is wanted?

</details>

<details>
<summary>Hint 2: from a position to a label</summary>

`np.argmin` gives for each asked row the position of its neighbor. An array of positions can be used as an index into `y`.

</details>

## Theory

### What a training error says

Close to nothing. It says how well the model can describe rows that it has seen. A model that can hold all of them describes them perfectly, whatever they are.

The interesting number is the error on *new* rows from the same source. The difference of the two is called the generalization gap. A gap near 0 means that what the model has learned holds elsewhere too. For labels from a coin with two sides, no model can do better than one half on new rows, so a perfect training error always means a gap of one half.

### The same with a network

For a long time, people explained good networks by their size: too few weights to learn everything by heart, so they are forced to find a rule. Then somebody trained a usual network on [random labels](research-generalization-shuffle-labels), and it reached a training error of 0. The same network, the same settings, once with a small gap and once with the largest possible one. So the gap is not a property of the network alone. It depends on the data as well, and on what the training finds first.

## Explanation

The squared distances are enough, because the root does not change which one is the smallest.

On the training rows, each row is its own nearest neighbor with the distance 0. That is why the training error is 0, unless two equal rows have different labels.

For large tables, $M \times N \times D$ numbers do not fit into memory. Then one computes $\|a\|^2 + \|b\|^2 - 2\,a \cdot b$ with a matrix product, in blocks.

## Afterwards

<details>
<summary>What does a training error of 0 tell you about a model?</summary>

That it can describe the rows it has seen. A list of all rows can do that too. Whether it has found a rule only shows on new rows.

</details>

<details>
<summary>What is the generalization gap of a perfect memory if the labels are coin tosses?</summary>

One half. The training error is 0, and on new rows nobody can be right more often than half of the time.

</details>
