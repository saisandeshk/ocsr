---
name: semi-supervised-label-propagation
title: A label that is passed from neighbor to neighbor (label propagation)
tags: [semi-supervised, graphs, linear-algebra]
difficulty: Advanced
---

## Statement

Two crescents of points, and one label in each. The nearest label is a poor adviser: the tip of one crescent lies close to the middle of the other. But every point has neighbors, and they have neighbors. If each asks its neighbors again and again, the label walks along its crescent and does not jump the gap.

$W$, $(N, N)$, says how strongly each two points are tied together. It is symmetric with zeros on the diagonal. With $d_i$ as the sum of row $i$, the ties are balanced first:

$$S_{ij} = \frac{W_{ij}}{\sqrt{d_i d_j}}$$

$Y$, $(N, K)$, holds a 1 for the class of each labeled point, and zeros elsewhere. The scores $F$ begin as $Y$, and in each step every point takes the share $\alpha$ of what its neighbors say and keeps the share $1 - \alpha$ of its own label:

$$F \leftarrow \alpha\, S F + (1 - \alpha)\, Y$$

- `propagate(W, Y, alpha, steps)` returns $F$ after so many steps, $(N, K)$.
- `settled(W, Y, alpha)` returns what $F$ becomes after infinitely many steps, without a loop.

### Example

Two crescents of 60 points each. The label with the larger score is the answer. The nearest label is right for five of six points.

```python
rng = np.random.default_rng(0)
t, truth = np.tile(np.linspace(0, np.pi, 60), 2), np.repeat([0, 1], 60)
X = np.column_stack([np.cos(t), np.sin(t)])
X[60:] = [1, 0.5] - X[60:]
X += 0.05 * rng.normal(size=X.shape)
Y = np.zeros((120, 2))
Y[30, 0] = Y[90, 1] = 1
squared = ((X[:, None] - X) ** 2).sum(axis=2)
print("nearest", (squared[:, [30, 90]].argmin(axis=1) == truth).mean().round(2))
W = np.exp(-squared / (2 * 0.1**2)) * (1 - np.eye(120))
for steps in (1, 10, 100, 1000):
    F = propagate(W, Y, 0.99, steps)
    print(steps, (F.argmax(axis=1) == truth).mean().round(2))
print("settled", (settled(W, Y, 0.99).argmax(axis=1) == truth).mean())
```

```text output
nearest 0.83
1 0.83
10 0.92
100 1.0
1000 1.0
settled 1.0
```

### Rules

- $0 < \alpha < 1$. Every point has at least one tie above 0.
- With 0 steps, `propagate` returns a copy of $Y$ as floats.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: no diagonal matrices</summary>

With `r = np.sqrt(W.sum(axis=1))`, the table `r[:, None] * r` holds $\sqrt{d_i d_j}$ for each pair.

</details>

<details>
<summary>Hint 2: when nothing changes any more</summary>

At the end, $F = \alpha S F + (1 - \alpha) Y$. Bring all terms with $F$ to one side. What remains is a system of linear equations with several right sides.

</details>

## Theory

### Why it settles

All eigenvalues of $S$ lie between $-1$ and $1$. Each step multiplies the influence of the past by $\alpha S$, so it shrinks at least by the factor $\alpha$. Written out,

$$F = (1 - \alpha) \left( Y + \alpha S Y + \alpha^2 S^2 Y + \dots \right)$$

The term $S^k$ counts the ways of $k$ steps along the ties. So a point gets a label from everywhere, and each way is worth less the longer it is. Ways within the crescent are many and strong, ways across the gap few and weak.

With $\alpha = 0.99$, a label still has a third of its strength after 100 steps. With 0.5, it is gone after ten.

### What it makes small

The result is also the $F$ for which the following is smallest, up to a factor: neighbors should have similar scores, and labeled points should stay close to their labels. $\alpha$ says how much the first counts compared with the second. That is why the method is also called *label spreading*, as opposed to a version that holds the given labels fixed.

## Explanation

The number of steps in the example shows how the labels walk: after one step, only the neighborhood has heard something. Points without any score get the answer 0 by default, which is right for half of them. After a few hundred steps, everybody has heard.

The scores are small and do not add up to 1. Only their comparison matters. If one class has many more labels than the other, its scores are larger everywhere, and one divides each column by its sum before comparing.

All depends on the ties. If they reach too far, the labels jump the gap, as in [spectral clustering](unsupervised-spectral-clustering), which rests on the same matrix $S$. If they are too short, islands remain that no label reaches, and `settled` gives them zeros.

`LabelSpreading` in scikit-learn does this, with $\alpha = 0.2$ as its default. It is a method for the rows that are there. A new point has no place in the graph, and one gives it the weighted answer of its neighbors.

In networks on graphs, the same step $S F$ stands in every layer, with weights that are learned in between.

## Afterwards

<details>
<summary>What does each point do in one step of label propagation?</summary>

It takes the mean of what its neighbors say, weighted by the ties, and mixes in its own label, if it has one.

</details>

<details>
<summary>Why does a label not jump from one crescent to the other?</summary>

Each way across the gap goes over weak ties. The ways along the crescent are many, and each of their ties is strong.

</details>

<details>
<summary>How do you get the end result without iterating?</summary>

Solve the linear system $(I - \alpha S) F = (1 - \alpha) Y$.

</details>
