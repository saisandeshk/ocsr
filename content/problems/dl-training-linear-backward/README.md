---
name: dl-training-linear-backward
title: Three gradients of a linear layer
tags: [deep-learning, layers, backpropagation]
difficulty: Intermediate
---

## Statement

Training a network is mostly this function, run once for every linear layer. The layer computed $y = x W^{\top} + b$. Now the gradient for $y$ comes back from above, and the layer has to turn it into three: one for its input, which goes on to the layer below, and one each for the weight and the bias, which the optimizer uses.

Write `linear_backward(grad_output, x, weight)`.

| | shape |
| --- | --- |
| `grad_output`, $G = \partial L / \partial y$ | `(..., out)` |
| `x`, the input of the forward pass | `(..., in)` |
| `weight` | `(out, in)` |

It returns the tuple `(grad_x, grad_weight, grad_bias)`. Every gradient has the shape of the thing it belongs to: `(..., in)`, `(out, in)` and `(out,)`.

The dots stand for any number of axes, as in [the forward pass](dl-training-linear-forward): a batch, or a batch of sentences.

### Example

Two items with three features, and a layer with two outputs. Only the second output of the second item has a gradient, so only that item and only the second row of the weight are concerned.

```python
x = np.array([[1, 2, 3], [4, 5, 6]])
weight = np.array([[1, 0, 1], [0, 2, 0]])
grad_x, grad_weight, grad_bias = linear_backward(
    np.array([[0, 0], [0, 1]]), x, weight
)
print(grad_x)
print(grad_weight)
print(grad_bias)
```

```text output
[[0 0 0]
 [0 2 0]]
[[0 0 0]
 [4 5 6]]
[0 1]
```

### Rules

- The gradients for weight and bias are sums over all items, not means. If the loss is a mean, `grad_output` contains the division already.
- Write it without a loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one item, one number</summary>

Take $y_j = \sum_i W_{ji} x_i + b_j$ for one item. What is the derivative of $y_j$ for $W_{ji}$, for $x_i$ and for $b_j$?

</details>

<details>
<summary>Hint 2: let the shapes help</summary>

For a batch, you have `(batch, out)`, `(batch, in)` and `(out, in)`. Which product of two of them, one perhaps transposed, gives `(batch, in)`? Which gives `(out, in)`, and which axis disappears in it?

</details>

<details>
<summary>Hint 3: more axes than two</summary>

For the weight it does not matter which sentence an item comes from, because all of them are added up. `reshape(-1, n)` turns any number of axes before the last into a single one.

</details>

## Theory

### From one number to a matrix product

One weight $W_{ji}$ connects input $i$ with output $j$, and it does so for every item $n$. A small change of it moves $y_{nj}$ by $x_{ni}$ times that change, so

$$\frac{\partial L}{\partial W_{ji}} = \sum_n G_{nj}\, x_{ni} = (G^{\top} X)_{ji}$$

The sum over the items is the inner sum of the matrix product. For the bias the factor $x_{ni}$ is 1, which leaves $\sum_n G_{nj}$. An input $x_{ni}$ takes part in all the outputs of its own item, and in no other:

$$\frac{\partial L}{\partial x_{ni}} = \sum_j G_{nj}\, W_{ji} = (G W)_{ni}$$

## Explanation

Forward multiplies by $W^{\top}$, and backward by $W$. The gradient for `x` keeps the items apart, and `@` handles any number of axes in front. The gradient for the weight mixes them, so `reshape` first makes one long list of items.

The two mistakes that nobody reports are a mean in place of the sum, which looks like a different learning rate, and a missing transpose in a square layer. Comparing with measured slopes finds both.

The function needs `x` from the forward pass. This is why training takes so much more memory than running a model: the input of every layer has to be kept until the gradient comes back.

## Afterwards

<details>
<summary>What are the three gradients of $Y = X W^{\top} + b$, given $G = \partial L / \partial Y$?</summary>

$G W$ for the input, $G^{\top} X$ for the weight, and the sum of the rows of $G$ for the bias.

</details>

<details>
<summary>Why does a linear layer have to keep its input during training?</summary>

The gradient for the weight is $G^{\top} X$. Without the input it cannot be computed.

</details>

<details>
<summary>The gradient for the weight of one item is an outer product. What is it for a batch?</summary>

The sum of the outer products of all items. $G^{\top} X$ computes exactly that sum.

</details>
