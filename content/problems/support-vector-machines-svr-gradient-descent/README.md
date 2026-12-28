---
name: support-vector-machines-svr-gradient-descent
title: Of all lines that are good enough, the flattest (support vector regression)
tags: [regression, svm, geometry]
difficulty: Intermediate
---

## Statement

A thermometer is accurate to half a degree. A line that misses each measurement by less than that is as good as the data. It would be odd to punish it. *Support vector regression* does not: it has a tolerance $\varepsilon$, and a miss inside it costs nothing:

$$\ell(r) = \max(0,\; \lvert r \rvert - \varepsilon)$$

Then there are many lines without any cost, and one can choose among them. The machine takes the *flattest*, the one with the smallest $\lvert \text{slope} \rvert$, because it claims the least.

For a single input, the flattest line can be found exactly. Think of each point as a gate of the height $2\varepsilon$. A line $a x + b$ has to pass all gates. Two points with $x_i < x_j$ alone allow the slopes

$$\frac{(y_j - y_i) - 2\varepsilon}{x_j - x_i} \;\le\; a \;\le\; \frac{(y_j - y_i) + 2\varepsilon}{x_j - x_i}$$

and a slope that every *pair* allows is allowed by all points together.

- `epsilon_loss(input, target, epsilon)` returns the mean of $\ell$ over all numbers, as a `float`. Both arrays have the same shape.
- `flattest_line(x, y, epsilon)` returns the pair `(slope, intercept)` of floats, or `None` if no line passes all gates. `x` and `y` are $(N,)$, and all values in `x` are different.

### Example

Six measurements that rise a little. With a tolerance of 0.5 the flattest line still rises. With 2, a constant is good enough. With 0.05, no line will do.

```python
x = np.arange(6.0)
y = np.array([1.0, 1.6, 1.9, 2.7, 2.8, 3.4])
for epsilon in (0.05, 0.5, 2.0):
    line = flattest_line(x, y, epsilon)
    print(epsilon, line and np.round(line, 3))
slope, intercept = flattest_line(x, y, 0.5)
print((y - slope * x - intercept).round(2))
print(epsilon_loss(np.array([1.0, 2.0, 5.0]), np.array([1.4, 2.0, 2.0]), 0.5))
```

```text output
0.05 None
0.5 [0.28 1.5 ]
2.0 [0.  2.2]
[-0.5  -0.18 -0.16  0.36  0.18  0.5 ]
0.8333333333333334
```

### Rules

- With the slope fixed, several intercepts may be allowed. Take the middle: halfway between the smallest and the largest $y_n - a x_n$.
- Allow `1e-9` for rounding: if the lowest and the highest slope cross by no more than this, there is a line.
- $\varepsilon \ge 0$ and $N \ge 2$. `x` need not be sorted. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from pairs to one interval</summary>

Each pair gives a lowest and a highest slope. A slope that suits all pairs is at least the largest of the lowest ones, and at most the smallest of the highest ones.

</details>

<details>
<summary>Hint 2: the flattest one in an interval</summary>

Which number between 2 and 5 is closest to 0? Which one between $-3$ and $-1$? And between $-1$ and 4?

</details>

## Theory

### Why pairs are enough

Fix a slope $a$. The point $n$ allows the intercepts from $y_n - a x_n - \varepsilon$ to $y_n - a x_n + \varepsilon$. These are intervals on a line, and intervals on a line have a common point as soon as each two of them do. Two of them overlap if

$$\left| (y_j - a x_j) - (y_i - a x_i) \right| \le 2\varepsilon$$

Solved for $a$, this is the condition above.

### Why flat?

The slope says how much the prediction changes when the input does. Noise in $x$ is multiplied by it. For many inputs, the machine minimizes $\lVert w \rVert^2$, the same term as in [ridge regression](regularized-linear-models-ridge-regression) and in the [classifier](support-vector-machines-margin-maximization). There it made the street wide, here it makes the function calm.

## Explanation

In the example with $\varepsilon = 0.5$, only the first and the last point touch their gates: their misses are $-0.5$ and $0.5$. They are the support vectors. All others lie inside, and could be deleted without changing the line. In ordinary regression, each point has a say.

Look at the misses again: they are far from balanced, and the slope is too small by about 0.2. The line is not the *best guess* for the trend, but the most modest one within the tolerance. So $\varepsilon$ should be no larger than the noise.

Real data have outliers, and then no line passes. `SVR` in scikit-learn minimizes $\frac{1}{2} \lVert w \rVert^2 + C \sum_n \ell(r_n)$, so a point outside of the tolerance is allowed, and pays in proportion to its distance. For $\varepsilon = 0$ and a large $C$, this is the [absolute error](linear-regression-l1-loss-mae). With a [kernel](support-vector-machines-rbf-kernel) in place of the dot product, the line becomes a smooth curve.

## Afterwards

<details>
<summary>What does support vector regression do with a miss that is smaller than its tolerance?</summary>

Nothing. It costs nothing, and the point has no say in the result.

</details>

<details>
<summary>Which line does it take among those that cost nothing?</summary>

The flattest, the one with the smallest weights.

</details>

<details>
<summary>What goes wrong with a tolerance that is larger than the noise?</summary>

The line is flatter than the trend in the data. In the end it is a constant.

</details>
