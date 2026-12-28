---
name: instance-based-probabilistic-gaussian-processes
title: A curve that says where it knows nothing (Gaussian process)
tags: [regression, probability, kernels, uncertainty]
difficulty: Advanced
---

## Statement

Four measurements, and a curve through them. Most models give a number for every place, also for one far away from all measurements, and do not say that it is made up. A *Gaussian process* gives two numbers: a prediction, and how far the truth may be from it.

It assumes only that neighboring places have similar values. How similar, says a kernel with the length $\ell$ and the variance $s$:

$$k(a, b) = s \cdot e^{-\lVert a - b \rVert^2 / (2 \ell^2)}$$

With $K = k(X, X) + \sigma^2 I$ for the $N$ measured places, where $\sigma^2$ is the variance of the measuring error, and $k_*$ for the similarities of a new place to all of them, $(N,)$:

$$\text{mean} = k_*^\top K^{-1} y, \qquad \text{variance} = s - k_*^\top K^{-1} k_*$$

- `gp_predict(X, y, X_new, length, variance, noise)` returns the pair `(mean, std)`, each $(M,)$, where `std` is the root of the variance. `X` is $(N, D)$, `y` is $(N,)$, `X_new` is $(M, D)$, and `noise` is $\sigma^2$.
- `log_evidence(X, y, length, variance, noise)` says how well these three settings fit the measurements, as a `float`:

$$-\frac{1}{2} y^\top K^{-1} y - \frac{1}{2} \ln \det K - \frac{N}{2} \ln 2\pi$$

`kernel(A, B, length, variance)` is given and returns $k$ for all pairs of rows.

### Example

Four points of a sine curve. Between 2 and 3 the process is right and sure. At 12, far away from everything, it falls back to 0 and says that it knows nothing. Then the evidence for three lengths, from 12 points.

```python
X = np.array([[1.0], [2.0], [3.0], [6.0]])
X_new = np.array([[2.5], [4.5], [6.0], [12.0]])
mean, std = gp_predict(X, np.sin(X[:, 0]), X_new, 1.0, 1.0, noise=1e-4)
print(np.sin(X_new[:, 0]).round(2), mean.round(2), std.round(2), sep="\n")
X = np.linspace(0, 10, 12)[:, None]
for length in (0.1, 1.5, 20.0):
    print(length, round(log_evidence(X, np.sin(X[:, 0]), length, 1.0, 1e-2), 1))
```

```text output
[ 0.6  -0.98 -0.28 -0.54]
[ 0.56 -0.22 -0.28 -0.  ]
[0.13 0.86 0.01 1.  ]
0.1 -13.8
1.5 -4.3
20.0 -246.0
```

### Rules

- `noise` is above 0. It belongs to the measurements only: the `std` that is asked for is that of the true curve, without a new measuring error.
- Rounding can make a variance slightly negative. Count it as 0 then.
- The logarithm of the determinant has to be right for 500 points, where the determinant itself is rounded to 0.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one matrix, two right sides</summary>

Both formulas need $K^{-1}$ times something. `np.linalg.solve(K, B)` takes several right sides at once, as columns. You need neither `inv` nor the $(M, M)$ matrix of the new places with each other.

</details>

<details>
<summary>Hint 2: only the diagonal</summary>

For the variance one needs the dot product of each column of $k_*$ with the matching column of $K^{-1} k_*$. Multiply number by number and add up over the measured places.

</details>

<details>
<summary>Hint 3: a determinant without overflow</summary>

`np.linalg.slogdet` returns the sign and the logarithm.

</details>

## Theory

### Where the formulas come from

Take the measured values and the unknown value at one new place as one long random vector with a normal distribution. The kernel gives its covariances. For two normal numbers with the variances 1 and the correlation $\rho$, knowing that the first is $y$ gives the second the mean $\rho y$ and the variance $1 - \rho^2$. The two formulas are the same statement for many numbers at once: $k_*^\top K^{-1}$ takes the place of $\rho$.

Look at the variance: it begins at $s$, what one knows before any measurement, and each measurement nearby takes something away. $y$ does not appear in it. So one can say *before* measuring where a measurement would help most.

### What the evidence weighs

The first term rewards settings under which the measurements are not surprising. The second one punishes settings that would allow everything: with a tiny length, each point is free, $K$ is nearly diagonal and its determinant is large. So the evidence has its maximum in between, and one can choose the length on the training points alone, without holding any back.

## Explanation

At 4.5 the prediction is far off: $-0.22$ where the truth is $-0.98$. And the process says so: its standard deviation of 0.86 covers the miss. That is worth more than a good guess without a warning.

The certainty is only as good as the kernel. With a length that is far too large, the process is sure and wrong. The evidence notices this, as the last lines show: a length of 20 cannot explain a curve that turns three times.

The table $K$ has $N^2$ numbers, and solving takes about $N^3 / 3$ steps. For 1,000 points that is nothing, for 100,000 it is too much. So Gaussian processes are for few and expensive measurements: a drill hole, a night of training. [Bayesian optimization](evaluation-bayesian-optimization) asks one where to measure next.

The mean is the same as in [kernel ridge regression](research-ntk-kernel-ridge) with $\lambda = \sigma^2$. The standard deviation is what one gets on top. In serious programs one uses the [Cholesky factor](math-positive-definite-matrices) of $K$ for everything. It is twice as fast, and the determinant falls out of it.

## Afterwards

<details>
<summary>What does a Gaussian process predict far away from all measurements?</summary>

Its starting point: the mean 0 and the full variance of the kernel. It says that it knows nothing there.

</details>

<details>
<summary>On what does its uncertainty depend, and on what not?</summary>

On the places of the measurements and on the kernel. The measured values do not appear in it.

</details>

<details>
<summary>How do you choose the length of the kernel without holding points back?</summary>

With the evidence. It rewards settings that explain the measurements, and punishes those that would explain anything.

</details>
