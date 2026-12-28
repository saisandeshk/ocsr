---
name: dl-training-vanishing-exploding-gradients
title: Why the first layers learned nothing
tags: [deep-learning, gradients, initialization]
difficulty: Advanced
---

## Statement

For decades, hardly anybody could train a network with twenty layers. The last layers learned, and the first ones stayed as random as they began. The reason shows if one follows the gradient on its way back and measures how long it is after each layer.

Take a network without biases, with one matrix for each layer:

$$h_0 = x, \qquad h_l = \tanh(W_l\, h_{l-1}), \quad l = 1, \dots, L$$

Let the result be the sum of all entries of $h_L$. So the gradient at $h_L$ is a vector of ones. One layer further back it is

$$g_{l-1} = W_l^\top \big( g_l \odot (1 - h_l^2) \big)$$

since $1 - \tanh^2$ is the slope of $\tanh$.

Write `gradient_sizes(weights, x)`. `weights` is a list of $L$ matrices, `x` is $(D,)$. Return an array of shape $(L + 1,)$: the lengths of $g_0, g_1, \dots, g_L$, in this order.

### Example

Thirty layers of 100 units. The weights are random, with the standard deviation $c / \sqrt{100}$. For $c = 0.5$, next to nothing arrives at the input. For $c = 3$, the gradient explodes. In between, it survives.

```python
rng = np.random.default_rng(0)
x = rng.normal(size=100)
print("layer", [0, 10, 20, 30])
for c in (0.5, 1.0, 3.0):
    weights = [rng.normal(size=(100, 100)) * c / 10 for _ in range(30)]
    print(c, [f"{size:.1e}" for size in gradient_sizes(weights, x)[::10]])
```

```text output
layer [0, 10, 20, 30]
0.5 ['5.3e-09', '6.8e-06', '9.1e-03', '1.0e+01']
1.0 ['2.0e+00', '8.1e+00', '1.0e+01', '1.0e+01']
3.0 ['3.3e+05', '1.1e+04', '4.7e+02', '1.0e+01']
```

### Rules

- The matrices need not be square. $W_l$ is $(D_l, D_{l-1})$.
- $L$ may be 0. Then the only gradient is that at `x`, a vector of ones.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two trips</summary>

The way back needs all $h_l$. So where do they come from, and what do you have to keep?

</details>

<details>
<summary>Hint 2: one step back</summary>

Which comes first on the way back through $\tanh(W h)$: the slope of the $\tanh$, or the matrix?

</details>

## Theory

### What one layer does to the length

Let $u = g_l \odot (1 - h_l^2)$. Entry $j$ of $W^\top u$ is $\sum_i W_{ij} u_i$. The weights are independent with the mean 0 and the variance $\sigma^2$, so this sum has the variance $\sigma^2 \lVert u \rVert^2$. There are $n$ such entries:

$$\lVert g_{l-1} \rVert^2 \approx n \sigma^2 \cdot \lVert u \rVert^2$$

Let $d$ be the mean of the squared slopes $(1 - h_l^2)^2$. Then $\lVert u \rVert^2 \approx d\, \lVert g_l \rVert^2$, and so each layer multiplies the squared length by about

$$\chi = n \sigma^2 d = c^2 d$$

After $L$ layers, it is $\chi^L$. For $c = 0.5$, the slopes are near 1, so $\chi \approx \frac{1}{4}$. Over 30 layers the length falls by a factor of $2^{30}$, a billion. There is no harmless value but $\chi = 1$: anything else, taken to the power of the depth, goes to 0 or to infinity.

## Explanation

The gradient of a weight in layer $l$ is $g_l$ times the slope times $h_{l-1}$. So if $g_l$ is a billion times smaller in the first layer than in the last one, then so are its steps. No learning rate suits both.

Early networks used the *sigmoid* function, whose slope is at most $\frac{1}{4}$. With weights of a usual size, every layer shrank the gradient by a factor of 4 or more.

Large weights do not cure it for good. With $\tanh$ they push many units to $\pm 1$, where the slope is 0. For $c = 3$, the few units that are left pass on enough to make the gradient grow, and the training jumps around.

The remedies are known by now. Choose the [size of the random weights](dl-training-weight-initialization) such that $\chi = 1$. Use ReLU, whose slope is 1 for half of the units. Normalize after each layer. And above all, add [a direct path around each block](research-residual-stack). Against explosions, one [cuts the gradient to a fixed length](dl-training-gradient-clipping).

## Afterwards

<details>
<summary>Why do gradients vanish or explode in deep networks?</summary>

Each layer multiplies them by a factor. Unless it is very close to 1, its power over many layers goes to 0 or to infinity.

</details>

<details>
<summary>With which standard deviation of the weights does a layer of $n$ units with slope 1 keep the length of the gradient?</summary>

With $1 / \sqrt{n}$.

</details>

<details>
<summary>What is bad about weights that are too large in a network with $\tanh$?</summary>

Many units are pushed to $\pm 1$, where the slope is nearly 0. The others make the gradient explode.

</details>
