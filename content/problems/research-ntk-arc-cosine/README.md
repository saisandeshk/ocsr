---
name: research-ntk-arc-cosine
title: A layer with infinitely many units
tags: [kernels, probability, relu]
difficulty: Advanced
---

## Statement

A layer with random weights sends each input to $H$ numbers, $\max(0, w_h \cdot x)$. How similar are two inputs afterwards? With a few units, that depends on luck. With more and more of them, the luck averages out, and in the limit a formula remains. One can compute with a layer of infinitely many units.

As the similarity of two inputs after the layer, take the mean product over the units:

$$K(x, y) = \frac{1}{H} \sum_{h=1}^{H} \max(0, w_h \cdot x)\, \max(0, w_h \cdot y)$$

If all weights are drawn from $\mathcal{N}(0, 1)$, then for $H \to \infty$ this becomes

$$K_\infty(x, y) = \frac{\lVert x \rVert\, \lVert y \rVert}{2 \pi} \big( \sin\theta + (\pi - \theta) \cos\theta \big)$$

where $\theta$ is the angle between $x$ and $y$.

Write two functions. `X` is $(M, D)$ and `Y` is $(N, D)$, with one input in each row. Both return a table of shape $(M, N)$ with the similarity of each row of `X` to each row of `Y`.

`measured(X, Y, H, rng)` computes $K$ with $H$ random units, drawn as `rng.normal(size=(H, D))`.

`infinite(X, Y)` computes $K_\infty$.

### Example

Three inputs: two at a right angle, and one between them. More units come closer to the formula. Inputs at a right angle had the similarity 0 before the layer, and it is positive after it.

```python
X = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
rng = np.random.default_rng(0)
for H in (10, 1000, 100_000):
    print(H, measured(X[:1], X, H, rng).round(3))
print("infinite", infinite(X[:1], X).round(3))
```

```text output
10 [[0.23  0.173 0.401]]
1000 [[0.483 0.142 0.494]]
100000 [[0.505 0.159 0.537]]
infinite [[0.5   0.159 0.534]]
```

### Rules

- The similarity with an input of all zeros is 0.
- For two equal inputs, rounding can make the cosine a little larger than 1. The result must still be right, and not `nan`.
- The tests allow an absolute error of `1e-7` for `infinite`, for inputs with lengths around 1.
- Nothing that is passed in gets changed. There is no loop over pairs.

### Hints

<details>
<summary>Hint 1: measuring</summary>

The outputs of the layer for all rows of `X` form a table $(M, H)$. Which product of two such tables gives all mean products at once?

</details>

<details>
<summary>Hint 2: the angle</summary>

You get the cosine from the dot product and the two lengths. What do you do if a length is 0?

</details>

## Theory

### Only the angle matters

The product of the two outputs depends on $w$ only through $w \cdot x$ and $w \cdot y$. So only the part of $w$ within the plane of $x$ and $y$ counts. There it is a pair of independent normal numbers, whose direction $\varphi$ is evenly spread over the circle, and whose squared length $r^2$ has the mean 2, independent of the direction.

Let $x$ point to the angle 0 and $y$ to $\theta$. Then $w \cdot x = r \lVert x \rVert \cos\varphi$ and $w \cdot y = r \lVert y \rVert \cos(\varphi - \theta)$. Both are positive for $\varphi$ between $\theta - \frac{\pi}{2}$ and $\frac{\pi}{2}$. So the mean is

$$2\, \lVert x \rVert \lVert y \rVert \cdot \frac{1}{2\pi} \int_{\theta - \pi/2}^{\pi/2} \cos\varphi\, \cos(\varphi - \theta)\, d\varphi$$

With $\cos\varphi \cos(\varphi - \theta) = \frac{1}{2} \big( \cos\theta + \cos(2\varphi - \theta) \big)$, the first part gives $\frac{1}{2} (\pi - \theta) \cos\theta$, since the interval has the length $\pi - \theta$. The second one gives $\frac{1}{2} \sin\theta$. Together that is the formula.

## Explanation

Three cases show what it says. For $y = x$, it is $\frac{1}{2} \lVert x \rVert^2$: the units with a negative input are silent, and half of the size is gone. That is why weights for ReLU are drawn with [twice the usual variance](dl-training-weight-initialization). At a right angle, it is $\frac{1}{2\pi} \lVert x \rVert \lVert y \rVert$, and no longer 0. For opposite inputs it is 0, since no unit is on for both.

In a deep network with random weights, the formula is applied once per layer, with the results of the layer before as input. The cosine rises each time. After many layers all inputs look nearly the same, and there is nothing left to learn from. This is one reason why very deep plain networks are hard to train.

With such a kernel one can [predict without any weights](research-ntk-linear-kernel), as if with a network of infinite width.

The error of the measured value falls with $1 / \sqrt{H}$, like that of any mean of random numbers. A hundred times as many units give one more digit.

## Afterwards

<details>
<summary>What becomes of a random layer if its width goes to infinity?</summary>

The similarity of two outputs is no longer random. It is a fixed function of the lengths and the angle of the inputs.

</details>

<details>
<summary>By which factor does a ReLU layer with weights from $\mathcal{N}(0, 1)$ change the mean square of a signal, per unit?</summary>

It is half of the squared length of the input: the units with negative inputs give 0.

</details>

<details>
<summary>What does a deep random ReLU network do to the angle between two inputs?</summary>

It makes it smaller with each layer. In the end, all inputs look alike.

</details>
