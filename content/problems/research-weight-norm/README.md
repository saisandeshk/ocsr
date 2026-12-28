---
name: research-weight-norm
title: Length and direction, learned apart (weight normalization)
tags: [deep-learning, normalization, training]
difficulty: Advanced
---

## Statement

The weights of a unit are an arrow. Its direction says what the unit looks for, its length how loudly it answers. Gradient descent changes both at once, and a learning rate that is right for one may be wrong for the other. *Weight normalization* takes them apart. Each row $w$ of the matrix is made from an arrow $v$ of any length and a number $g$:

$$w = g\, \frac{v}{\lVert v \rVert}$$

The optimizer trains $v$ and $g$, and never sees $w$. For this it needs their gradients. Let $u = v / \lVert v \rVert$ be the direction, and $\nabla_w$ the gradient with respect to the row $w$. Then

$$\nabla_g = \nabla_w \cdot u, \qquad \nabla_v = \frac{g}{\lVert v \rVert} \left( \nabla_w - \nabla_g\, u \right)$$

- `weight_norm(v, g)` returns the matrix of the weights. `v` is $(\text{out}, \text{in})$, one arrow for each output, `g` is $(\text{out},)$, and the result is $(\text{out}, \text{in})$.
- `weight_norm_grads(v, g, grad_w)` returns the pair `(grad_v, grad_g)`, of the shapes of `v` and `g`. `grad_w` is $(\text{out}, \text{in})$.

### Example

First one row that can be followed by hand. Then a regression in which only the direction is trained, with three learning rates. The last column is the length of $v$. Plain descent on $w$ explodes with 0.5 and with 2.

```python
v, g = np.array([[3.0, 4.0]]), np.array([10.0])
grad_v, grad_g = weight_norm_grads(v, g, np.array([[1.0, 0.0]]))
print(weight_norm(v, g), grad_v, grad_g)

X = np.random.default_rng(0).normal(size=(100, 5)) * [1, 1, 1, 1, 3]
true = np.array([[1.0, 2.0, 0.0, -1.0, 0.5]])
for lr in (0.05, 0.5, 2.0):
    v, g = np.ones((1, 5)), np.array([np.linalg.norm(true)])
    for _ in range(400):
        error = X @ (weight_norm(v, g) - true).T
        grad_v, _ = weight_norm_grads(v, g, 2 * error.T @ X / 100)
        v = v - lr * grad_v
    print(f"{lr}: loss {np.mean(error**2):.1e}, length {np.linalg.norm(v):.1f}")
```

```text output
[[6. 8.]] [[ 1.28 -0.96]] [0.6]
0.05: loss 1.3e-28, length 2.4
0.5: loss 6.7e-19, length 9.4
2.0: loss 3.3e-09, length 27.7
```

### Rules

- Every row has a length of its own. No row of `v` is 0.
- `g` may be negative. Then `w` points the other way.
- No loops, and nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a length for each row</summary>

`np.linalg.norm` takes an `axis`. With `keepdims=True` the lengths are a column, and a division by them goes row by row.

</details>

<details>
<summary>Hint 2: the gradient of the length</summary>

$\nabla_w \cdot u$ is one number for each row: multiply the two matrices number by number, and add up along the row.

</details>

## Theory

### Where the two gradients come from

If only $g$ changes, $w$ moves along $u$. So the slope of the loss is the part of $\nabla_w$ that points along $u$, which is $\nabla_w \cdot u$.

If only $v$ changes, the length of $w$ stays $g$, and $w$ can only turn. So the part of $\nabla_w$ along $u$ has no effect, and it is taken away: $\nabla_w - (\nabla_w \cdot u)\,u$. A long arrow turns less than a short one for the same step, which gives the factor $1 / \lVert v \rVert$, and a long $w$ moves further for the same turn, which gives $g$.

### The arrow only gets longer

$\nabla_v$ is perpendicular to $v$. After a step with the learning rate $\eta$, Pythagoras says

$$\lVert v' \rVert^2 = \lVert v \rVert^2 + \eta^2 \lVert \nabla_v \rVert^2$$

So $v$ grows with every step, and never shrinks. A longer $v$ turns less. If the learning rate is too large, $v$ becomes long at once, the turns become small, and the training calms down by itself. The example shows it. Plain descent explodes here above a rate of about 0.1. With 0.5 and with 2, the arrow grows, and the run arrives all the same.

## Explanation

`unit` holds the directions, and everything else is written with it. The mistake to look out for is a single length for the whole matrix. With one row, nobody notices.

[Batch norm](dl-training-batchnorm) divides by numbers from the batch, so each example depends on the others. Weight normalization looks only at the weights. It works with a batch of one, in recurrent networks and in reinforcement learning, and costs nothing at prediction time: compute $w$ once and forget $v$ and $g$. On the other hand, it does not keep the activations at a fixed size. The paper sets $g$ and the biases from one first batch for this reason.

In PyTorch it is `torch.nn.utils.parametrizations.weight_norm(layer)`. It keeps `g` as a column of the shape $(\text{out}, 1)$, and one row is one output, as here.

The same thing happens unasked in every network with batch norm or layer norm: the length of the weights before the norm has no effect on the output, so their gradient is perpendicular to them, and they grow. Weight decay then works against this growth, and the two together set the true size of the steps.

## Afterwards

<details>
<summary>Into which two things does weight normalization split the weights of a unit?</summary>

Into a direction, $v / \lVert v \rVert$, and a length $g$. Both are trained, each with its own gradient.

</details>

<details>
<summary>Why does $v$ grow with every step of plain gradient descent?</summary>

Its gradient is perpendicular to it, because its length has no effect on the weights. A step at a right angle always makes an arrow longer.

</details>

<details>
<summary>What happens if the learning rate for $v$ is far too large?</summary>

The first steps make $v$ very long. A long arrow turns only a little with each step, so the training calms down instead of exploding.

</details>
