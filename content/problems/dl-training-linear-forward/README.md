---
name: dl-training-linear-forward
title: A linear layer, with the weight as PyTorch keeps it
tags: [deep-learning, layers]
difficulty: Beginner
---

## Statement

Nearly every weight of a transformer sits in a linear layer. It takes the features of one item, here two, and makes new ones from them, here three. PyTorch keeps one row of the weight for each output, so the shape is `(out_features, in_features)`, with the output first.

Write `linear_forward(x, weight, bias)`. Each output is one row of the weight times the features, plus one number of the bias:

$$y_j = \sum_i W_{ji}\, x_i + b_j$$

| | shape |
| --- | --- |
| `x` | `(..., in_features)` |
| `weight` | `(out_features, in_features)` |
| `bias` | `(out_features,)`, or `None` |
| result | `(..., out_features)` |

The dots stand for any number of axes, none included: `(batch, in)` for a table, `(batch, tokens, in)` in a transformer. The layer does the same for every item along them.

### Example

Two items with two features. The third output adds up both features, and its bias is 10.

```python
weight = np.array([[1, 0], [0, 1], [1, 1]])
bias = np.array([0, 0, 10])
print(linear_forward(np.array([[1, 2], [5, 5]]), weight, bias))
```

```text output
[[ 1  2 13]
 [ 5  5 20]]
```

### Rules

- With `bias=None` nothing is added.
- A square weight does not say which axis is the input. The tests have some, and the order above holds for them too.
- Write it without a loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the shapes side by side</summary>

Write down `(batch, in)` and `(out, in)`. For a matrix product, the last length on the left has to meet the first length on the right. What has to happen to the weight?

</details>

<details>
<summary>Hint 2: more axes</summary>

`A @ B` with a matrix on the right works on the last axis of `A` and leaves all the axes before it alone. Check whether that covers `(batch, tokens, in)` and `(in,)`.

</details>

<details>
<summary>Hint 3: adding the bias</summary>

The product ends in an axis of length `out`, and so does the bias. Broadcasting lines up shapes from the right.

</details>

## Theory

### Why the batch comes first and the weight is turned

For a single item, a column vector, the formula is $y = W x + b$, and the shapes read `(out, in)` times `(in,)`. That is why the output comes first.

Data arrives as rows. So transpose the whole equation: $y^{\top} = x^{\top} W^{\top} + b^{\top}$. With one row for each item this becomes

$$Y = X W^{\top} + b$$

It is the same layer. Only the items lie as rows, which is how a batch is stored.

## Explanation

One line does the work, because `@` treats everything before the last axis of `x` as a batch. A transformer uses this all the time: the layer is applied to every token of every sentence, with the same weight, and no token sees another.

A forgotten transpose raises an error as long as `in` and `out` differ. For a square layer it runs, and even trains, but it is a different function: weights loaded from a file then give nonsense. Test code like this with lengths that differ.

`torch.nn.Linear(in, out, bias=False)` leaves the bias out, as Llama does in all its layers.

## Afterwards

<details>
<summary>In which shape does `torch.nn.Linear(2, 3)` keep its weight, and what does it compute?</summary>

`(3, 2)`, one row for each output. It computes `x @ weight.T + bias`.

</details>

<details>
<summary>What does a linear layer do with an input of shape `(batch, tokens, features)`?</summary>

It applies the same weight to the last axis, for every token on its own. The result is `(batch, tokens, out)`.

</details>

<details>
<summary>Why is a square weight a bad test for a linear layer?</summary>

Without the transpose the shapes still fit, and the wrong result raises no error.

</details>
