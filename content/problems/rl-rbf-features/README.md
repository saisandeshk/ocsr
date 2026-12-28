---
name: rl-rbf-features
title: Ask the nearest ones (radial basis functions)
tags: [reinforcement-learning, estimation, features]
difficulty: Intermediate
---

## Statement

You know what five places are worth, and stand somewhere between them. A good guess listens to all five, and to the near ones more. This turns any state into features: choose $K$ *centers* $c_k$, and let feature $k$ say how close the state $x$ is to center $k$. A bell curve with the width $\sigma$ does it:

$$\phi_k(x) = \exp\!\left(-\frac{\lVert x - c_k \rVert^2}{2\sigma^2}\right) \qquad\qquad \bar\phi_k(x) = \frac{\phi_k(x)}{\sum_j \phi_j(x)}$$

The features on the left are the *radial basis functions*. Those on the right are *normalized*: shares that add up to 1. With them, the worth $w \cdot \bar\phi(x)$ is a weighted mean of the weights.

- `bumps(x, centers, width)` returns $\phi$ for all states at once, $(N, K)$. `x` is $(N, D)$ and `centers` is $(K, D)$.
- `shares(x, centers, width)` returns $\bar\phi$, $(N, K)$. The rows add up to 1 for every state and every width above 0, also far from all centers.

### Example

Centers at 0, 1, 2, 3 and 4 with the weights 0, 1, 4, 9 and 16. The states lie between them, and one far outside.

```python
centers, w = np.arange(5.0)[:, None], np.arange(5.0) ** 2
x = np.array([[0.4], [1.5], [2.0], [2.6], [9.0]])
print("state      ", *(f"{v:4.1f}" for v in x[:, 0]))
for width in (0.05, 0.5, 5.0):
    for name, features in (("bumps", bumps), ("shares", shares)):
        worth = features(x, centers, width) @ w
        print(f"{name:6} {width:4}", *(f"{v:4.1f}" for v in worth))
```

```text output
state        0.4  1.5  2.0  2.6  9.0
bumps  0.05  0.0  0.0  4.0  0.0  0.0
shares 0.05  0.0  2.5  4.0  9.0 16.0
bumps   0.5  0.5  3.1  5.4  8.8  0.0
shares  0.5  0.4  2.5  4.2  7.1 16.0
bumps   5.0 25.0 27.7 28.6 29.3 15.9
shares  5.0  5.5  5.8  5.9  6.1  8.2
```

With narrow bumps, the places between the centers know nothing, and the shares take the nearest center. With wide ones, everything is nearly the same. In between lies a smooth curve.

### Rules

- No state gives `nan` or a warning, even if all of its bumps are so small that they are rounded to 0.
- At the same distance from two centers, both get the same share.

### Hints

<details>
<summary>Hint 1: all distances at once</summary>

`x[:, None, :] - centers` has the shape $(N, K, D)$. Square it and add up over the last axis.

</details>

<details>
<summary>Hint 2: when all bumps are 0</summary>

The exponents are still fine numbers, for example $-5000$ and $-9800$. A share does not change if you multiply all bumps of a row by the same factor. Which number can you subtract from all exponents of a row, so that the largest bump becomes 1?

</details>

## Theory

### What the width does

Take two centers with the squared distances $d_1^2 < d_2^2$ from the state. Their shares have the ratio

$$\frac{\bar\phi_1}{\bar\phi_2} = \exp\!\left(\frac{d_2^2 - d_1^2}{2\sigma^2}\right)$$

For a small $\sigma$ the ratio grows without bound, and the nearest center takes it all. For a large $\sigma$ it goes to 1, and all centers have the same say. A width of about the distance between two centers, or half of it, is a good beginning.

### What shares can promise

A weighted mean never leaves the range of what it averages. With weights between 0 and 16, no state is ever worth 17 or $-1$. That is valuable for a learner that builds guesses on its own guesses: between the centers, no guess is larger than the largest weight. The bumps promise nothing of the kind, since wide ones add up to more than 1.

It also has a price. Outside of all centers, the shares go on with the value of the last center, and with full confidence. The bumps fall to 0 there, which is at least a sign that nobody knows.

## Explanation

The shares are the softmax of $-\lVert x - c_k \rVert^2 / 2\sigma^2$. The largest exponent of the row is subtracted first, as in every [softmax](rl-alignment-policy-gradient-loss) that has to survive large numbers. Plain division gives 0/0 for the state 9.0 at the width 0.05.

If you know attention, you know this page: a query, keys, a softmax over how well they match, and a weighted mean of values. Here the match is the distance.

Compared with [tiles](rl-tile-coding), the values are smooth, and each state costs $K$ exponentials instead of a few additions. The number of centers for a grid grows with the number of dimensions in the same way. Where data is at hand, one puts the centers where the data is.

## Afterwards

<details>
<summary>What happens if the bumps are too narrow, and what if they are too wide?</summary>

Too narrow: a state hears only its nearest center, or nothing at all without normalizing, and little is passed on. Too wide: all states get almost the same features, and differences can no longer be expressed.

</details>

<details>
<summary>Why normalize the features?</summary>

Then the value is a weighted mean of the weights. It has no holes between narrow bumps, and never leaves the range of the weights.

</details>

<details>
<summary>How do you divide by a sum that is rounded to zero?</summary>

Do it before the exponential: subtract the largest exponent of the row. The shares stay the same, and the largest term becomes 1.

</details>
