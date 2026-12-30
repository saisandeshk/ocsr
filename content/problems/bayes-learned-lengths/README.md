---
name: bayes-learned-lengths
title: Which inputs matter? (a Gaussian process learns its settings)
tags: [bayesian statistics, kernels, gradients, regression]
difficulty: Mastery
---

## Statement

A hundred experiments, each with six knobs and one result. Which knobs matter, how fast does the result change with each of them, and how much of it is measuring error? A [Gaussian process](instance-based-probabilistic-gaussian-processes) with one length for each knob can say so. Usually one holds data back and tries out settings, but with eight settings there are far too many combinations. Here all of them are learned at once, from all the data, with a gradient that you work out by hand.

The $N$ places are the rows of `X`, `(N, D)`, and the results are `y`, `(N,)`. The covariance of two results is

$$K_{ij} = s \cdot \exp\Big(-\frac12 \sum_{d=1}^{D} \frac{(X_{id} - X_{jd})^2}{\ell_d^2}\Big) + \sigma^2 \,[i = j]$$

with a length $\ell_d$ for each input, the variance $s$ of the curve and the variance $\sigma^2$ of the measuring error. All of them are positive, so one works with their logarithms, in one array of the shape `(D + 2,)`:

$$\texttt{logs} = (\ln \ell_1, \dots, \ln \ell_D,\; \ln s,\; \ln \sigma^2)$$

Write three functions.

- `log_evidence(X, y, logs)` returns the logarithm of the probability density of the results under these settings, as a `float`:

$$E = -\frac12\, y^\top K^{-1} y - \frac12 \ln \det K - \frac N2 \ln 2\pi$$

- `slopes(X, y, logs)` returns the gradient of $E$ with respect to `logs`, `(D + 2,)`. The slope for $\ln \ell_1$ is the derivative with respect to this logarithm, not to $\ell_1$.
- `learn(X, y, start)` climbs from the settings `start` to a top of $E$ and returns the settings there, `(D + 2,)`.

Given are `kernel(A, B, logs)`, the matrix $K$ without the measuring error, and `predict(X, y, X_new, logs)`.

### Example

Six inputs, but only 0 and 3 have an influence. The measuring error has the standard deviation 0.1. `learn` is told none of this. The last two lines show the evidence, and how far the predictions for 1,000 new places are off, before and after.

```python
def curve(X):
    return np.sin(2 * X[:, 0]) + 0.5 * X[:, 3] ** 2 - 0.67

rng = np.random.default_rng(0)
X, X_new = rng.uniform(-2, 2, (100, 6)), rng.uniform(-2, 2, (1000, 6))
y = curve(X) + rng.normal(0, 0.1, 100)
start = np.zeros(8)
logs = learn(X, y, start)
print("lengths", [f"{length:.1f}" for length in np.exp(logs[:6])])
print("measuring error", round(np.exp(logs[-1] / 2), 2))
for settings in (start, logs):
    error = np.sqrt(np.mean((predict(X, y, X_new, settings) - curve(X_new)) ** 2))
    print(round(log_evidence(X, y, settings), 1), round(error, 3))
```

```text output
lengths ['1.6', '6308.5', '6222.2', '4.1', '3376.9', '228.1']
measuring error 0.1
-142.7 0.747
36.1 0.055
```

The great lengths can come out very different for you. Whether one is 300 or 6,000 makes no difference: over the whole range of this input, the curve does not change.

### Rules

- $E$ has to be right for 600 points, where the determinant itself is rounded to 0. $K$ is positive definite in all tests.
- `slopes` returns the exact gradient, not one from small changes of the settings. For 300 points and 80 inputs it needs less than 20 MB. One matrix of the size $N \times N$ has 0.7 MB, so a few of them are fine, but not one for each input at the same time.
- `learn` ends where each slope lies between $-0.01$ and $0.01$, and it raises a `ValueError` if it has not got there after 1,000 calls of `slopes`. Any way of climbing is allowed, also one from a library. In the tests, `start` consists of zeros, `X` has values between $-2$ and $2$, and $N = 80$.
- There can be several tops. The tests use curves like the one in the example. They accept any top whose evidence is at least that of good settings chosen by hand, minus 1, and that finds the same as in the example: short lengths for the inputs that matter, great ones for the others, and a measuring error close to 0.1.
- The mean of the curve is taken as 0, and nobody subtracts one from `y`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the determinant without overflow</summary>

The Cholesky factor $L$ with $K = L L^\top$ is a triangle. Its determinant is the product of the diagonal, so the logarithm is a sum. And $y^\top K^{-1} y$ is the squared length of $L^{-1} y$.

</details>

<details>
<summary>Hint 2: one formula for all settings</summary>

If one setting moves by a little, $K$ moves by a matrix $dK$. Two rules are enough:

$$d(K^{-1}) = -K^{-1}\, dK\, K^{-1} \qquad d \ln \det K = \operatorname{tr}(K^{-1} dK)$$

Write $\alpha = K^{-1} y$. Can you write $dE$ as the sum over all entries of one matrix times $dK$, entry by entry? This matrix is the same for all settings, so you compute it once.

</details>

<details>
<summary>Hint 3: the three kinds of dK</summary>

Let $S$ be the matrix from `kernel`. What is the derivative of $S_{ij}$ with respect to $\ln s$? With respect to $\ln \ell_d$? And that of $\sigma^2 [i = j]$ with respect to $\ln \sigma^2$? Each time, the thing itself comes back, times something simple.

</details>

<details>
<summary>Hint 4: climbing when the slopes are so different</summary>

The slope for the measuring error can be 1,000 times as large as that for a length. One step size for all does not work well. Give each setting a step of its own, and look only at the *sign* of its slope. If it is the same as last time, the step grows by a fifth. If it has turned, you have gone too far, and the step is halved. A setting whose slope is small enough already stays where it is.

</details>

## Theory

### The gradient

With $\alpha = K^{-1} y$ and the two rules from the second hint,

$$dE = \frac12\, y^\top K^{-1}\, dK\, K^{-1} y - \frac12 \operatorname{tr}(K^{-1} dK) = \frac12 \sum_{i,j} \big(\alpha_i \alpha_j - K^{-1}_{ij}\big)\, dK_{ij}$$

The second rule comes from the product of the eigenvalues, the first one from differentiating $K K^{-1} = I$.

The matrix in the brackets compares two things. If the settings are right, then $y y^\top$ is $K$ on average, and so $\alpha \alpha^\top$ is $K^{-1} K K^{-1} = K^{-1}$ on average. The slope measures how far the products of the results are from what the settings expect.

For the lengths, $\partial S_{ij} / \partial \ln \ell_d = S_{ij}\, (X_{id} - X_{jd})^2 / \ell_d^2$. This is where the logarithms pay off. A length can go from 1 to 1,000 in a few steps and never becomes negative.

### Why the evidence does not overfit

A small error on the known points is no achievement: with tiny lengths, the curve goes through every point. The evidence asks something else. It adds up how well each result is predicted from the ones *before* it, since a probability of many things is a product:

$$p(y_1, \dots, y_N) = p(y_1)\; p(y_2 \mid y_1)\; p(y_3 \mid y_1, y_2) \cdots$$

Each factor is a test on a point that has not been used yet. A curve that is free to do anything predicts nothing and gets a bad mark. An input that does not matter makes the points look farther apart than they are, and so the predictions get worse. Hence its length grows until it plays no role.

## Explanation

The matrix $\alpha\alpha^\top - K^{-1}$ needs the whole inverse. This is one of the few places where one does compute it. It costs about $N^3$ steps, and each further input only $N^2$. A gradient from small changes would cost two factorizations for each setting.

In the example, the error on new places falls to less than a tenth. Before, two points counted as similar only if all six knobs were close to each other, and with 100 points in six dimensions, hardly any two are. Afterwards, the process works in two dimensions, where 100 points are a lot.

That a great length means an input without influence is known as *automatic relevance determination*. Read it with care in the other direction. A short length means that the curve changes quickly along this input. An input with a long length can have a strong influence, if the curve is nearly a straight line along it.

The evidence can have several tops. One explains the results with a wavy curve and little error, another with a flat curve and much error. With few points, both can be reasonable, and where you start decides where you end. Programs start from several places and keep the best top. And whoever has many settings and few points can overfit the evidence as well.

GPyTorch gets these slopes from [automatic differentiation](dl-core-minimal-autograd-engine). For large $N$ it replaces the inverse and the trace by products of $K$ with a few vectors, some of them random.

## Afterwards

<details>
<summary>Why can one choose the settings of a Gaussian process without holding data back?</summary>

The evidence is a product of predictions, each result from those before it. So each point is a test for settings, before it is used.

</details>

<details>
<summary>Which matrix is all one needs for the gradient of the evidence, and what does it compare?</summary>

The products α αᵀ minus the inverse of K. If the settings are right, the two are equal on average.

</details>

<details>
<summary>What does it mean if a learned length is very great?</summary>

Over the range of the data, the curve hardly changes with this input. It can be left out.

</details>
