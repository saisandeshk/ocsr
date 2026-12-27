---
name: dl-core-backward-matmul
title: The gradient of a matrix product
tags: [deep-learning, autograd]
difficulty: Intermediate
---

## Statement

Nearly all of the time that goes into training a network is spent on matrix products, and most of these products are not in the forward pass. For every $C = A B$ on the way there, the way back computes two more: one for the gradient of `A` and one for that of `B`.

Write `matmul_backward(grad_output, a, b)`. It returns the tuple `(grad_a, grad_b)`.

| | shape |
| --- | --- |
| `a` | `(..., m, k)` |
| `b` | `(..., k, n)` |
| `grad_output`, $G = \partial L / \partial C$ | `(..., m, n)` |

The dots stand for a batch of matrices. One of the two may be without them: attention multiplies a batch of queries by a batch of keys, but a layer multiplies a whole batch by one weight. Every gradient has the shape of its input. `unbroadcast` from [the problem on sums](dl-core-backward-addition) is there for you.

### Example

One row times a matrix. Each element of `a` meets a whole row of `b`, and gets the sum of what that row brings.

```python
a = np.array([[1, 2]])
b = np.array([[1, 0, 1], [0, 1, 1]])
grad_a, grad_b = matmul_backward(np.array([[1, 1, 1]]), a, b)
print(grad_a)
print(grad_b)
```

```text output
[[2 2]]
[[1 1 1]
 [2 2 2]]
```

### Rules

- Two matrix products and no loop.
- A matrix that all of the batch shares gets the sum over the batch.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: one element</summary>

$C_{in} = \sum_j A_{ij} B_{jn}$. In which elements of $C$ does $A_{ij}$ appear, and with which factor? Add up what they send back.

</details>

<details>
<summary>Hint 2: only one way fits</summary>

You have three matrices of the shapes `(m, n)`, `(m, k)` and `(k, n)`, and may transpose them. Which product of two gives `(m, k)`? Try to find a second one. Then do the same for `(k, n)`.

</details>

<details>
<summary>Hint 3: a batch</summary>

`x.T` turns all axes around, the batch too. You need the last two swapped and the rest left alone. `swapaxes` can do that.

</details>

## Theory

### From one element to a product

$A_{ij}$ appears in the row $C_{i0}, C_{i1}, \dots$, each time with a factor from row $j$ of `B`. So

$$\frac{\partial L}{\partial A_{ij}} = \sum_n G_{in} B_{jn}$$

That is row $i$ of $G$ times row $j$ of $B$, and row $j$ of $B$ is column $j$ of $B^\top$. For all elements at once:

$$\frac{\partial L}{\partial A} = G B^\top \qquad\qquad \frac{\partial L}{\partial B} = A^\top G$$

For numbers these are the rules for a product: each factor gets the other one. The transposes only see to it that every pair of numbers meets that met on the way there.

## Explanation

The shapes leave one way to write each product, so you can find the formulas again whenever you need them. With square matrices they no longer help: `a.T @ g`, `g @ a.T` and `g @ b` all have the right shape, and only the first is right. That is why the tests use lengths that differ, and compare with measured slopes.

`b.T` for a batch of shape `(8, 5, 3)` has the shape `(3, 5, 8)`, because `.T` turns around all axes. `swapaxes(-1, -2)` leaves the batch where it is. In PyTorch and in newer versions of NumPy it is called `x.mT`.

If `b` is shared by the batch, `a.swapaxes(-1, -2) @ grad_output` has one gradient for each item, and they have to be added up. `unbroadcast` does that, and does nothing where there is nothing to do.

A forward pass costs one product, and the backward pass two of the same size. This is where the rule of thumb comes from that a training step costs about three times as much as a forward pass.

## Afterwards

<details>
<summary>How do you find the gradient of $C = AB$ again when you have forgotten it?</summary>

By the shapes. The gradient for `A` is `(m, k)`, and from `G`, `(m, n)`, and `B`, `(k, n)`, only $G B^\top$ gives that. For `B` it is $A^\top G$.

</details>

<details>
<summary>How much more than a forward pass does a training step cost, and why?</summary>

About three times as much. For each matrix product of the forward pass the backward pass computes two of the same size.

</details>
