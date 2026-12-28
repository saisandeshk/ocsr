---
name: research-ntk-kernel-ridge
title: Leave each point out, without fitting again
tags: [kernels, regression, cross-validation]
difficulty: Advanced
---

## Statement

To see whether a model has understood something, leave out one example, fit it to the others, and ask it for the missing one. Do this for each example, and the mean error is an honest grade. With 1000 examples, that means fitting 1000 times. For one important family of models, a single fit is enough, and the result is *exactly* the same.

The family is *kernel ridge regression*. The [kernel](research-ntk-linear-kernel) $K$ holds the similarity of all pairs of training examples. With $\lambda > 0$, one computes

$$a = (K + \lambda I)^{-1} y$$

and the prediction for a new example is the sum of the $a_i$, each times the similarity of the new example to example $i$. A larger $\lambda$ gives a smoother curve.

Write two functions. `K` is $(N, N)$ and `y` is $(N,)$.

`predict(K, y, K_new, lam)` returns the predictions for $M$ new examples, $(M,)$. `K_new` is $(M, N)$, the similarity of each new example to each training example.

`left_out_errors(K, y, lam)` returns for each example $y_i$ minus the prediction of the model that was fitted to the $N - 1$ others, $(N,)$, *without* fitting $N$ times.

### Example

Forty points on a sine curve, with some noise. The error on the training points only grows with $\lambda$, so it is of no use for choosing it. The left-out error has its smallest value where the error on 500 new points has it too.

```python
rng = np.random.default_rng(3)
x, x_new = rng.uniform(0, 6, size=40), rng.uniform(0, 6, size=500)
y = np.sin(x) + 0.3 * rng.normal(size=40)
y_new = np.sin(x_new) + 0.3 * rng.normal(size=500)
alike = lambda a, b: np.exp(-((a[:, None] - b) ** 2))
K, K_new = alike(x, x), alike(x_new, x)
print("lambda  seen  left out  new")
for lam in (0.0001, 0.01, 0.3, 10):
    seen = np.mean((y - predict(K, y, K, lam)) ** 2)
    left = np.mean(left_out_errors(K, y, lam) ** 2)
    new = np.mean((y_new - predict(K_new=K_new, K=K, y=y, lam=lam)) ** 2)
    print(lam, seen.round(3), left.round(3), new.round(3))
```

```text output
lambda  seen  left out  new
0.0001 0.067 0.2 0.128
0.01 0.085 0.164 0.11
0.3 0.09 0.132 0.103
10 0.264 0.296 0.206
```

### Rules

- `K` is symmetric and has no negative eigenvalue. `lam` is positive.
- `left_out_errors` solves systems with one matrix only, $K + \lambda I$. The tests call it with $N = 1200$ and expect the answer within a few seconds.
- The tests allow a relative error of `1e-6`.
- Nothing that is passed in gets changed, in particular not the diagonal of `K`.

### Hints

<details>
<summary>Hint 1: a trick with the missing value</summary>

Suppose that you did not leave out example $i$, but replaced $y_i$ by exactly what the others predict for it. Would the fit change? What would $a_i$ be then?

</details>

<details>
<summary>Hint 2: what follows</summary>

$a$ depends on $y$ in a straight line: changing $y_i$ by $d$ changes $a_i$ by $d$ times one entry of the inverse. Which entry?

</details>

## Theory

### One fit is enough

Let $p_i$ be the prediction for example $i$ from all the others, and $G = K + \lambda I$. Replace $y_i$ by $p_i$, and fit to all $N$ examples. The solution is the one from the $N - 1$ others, together with $a_i = 0$. Check it: the equations of the others hold, since example $i$ does not contribute. And equation $i$ says that the sum over the others is $p_i$, which is how $p_i$ was defined.

On the other hand, $a = G^{-1} y$. Changing $y_i$ to $p_i$ changes $a_i$ by $(p_i - y_i)\, (G^{-1})_{ii}$. The result has to be 0:

$$a_i + (p_i - y_i)\, (G^{-1})_{ii} = 0 \quad\Longrightarrow\quad y_i - p_i = \frac{a_i}{(G^{-1})_{ii}}$$

Everything on the right comes from one fit to all examples.

## Explanation

The error on the training points is always smaller than the honest one, since each point has pulled the curve towards itself. With a tiny $\lambda$ it is nearly 0, and the curve runs through the noise. The left-out error does not fall for that.

[Ordinary cross-validation](evaluation-nested-cross-validation) in ten parts is the method for all other models. It fits ten times and is a little pessimistic, since each model has seen only 90% of the data. The formula here works for every model whose predictions depend linearly on $y$, and so also for linear and [ridge regression](regularized-linear-models-ridge-regression).

$\lambda$ also makes the system solvable. If two examples are equal, $K$ has two equal rows and no inverse. With $\lambda$ on the diagonal it has one.

Networks of infinite width train to such a model, with [a kernel of their own](research-ntk-arc-cosine). The number of steps then plays the role of $\lambda$: stopping early acts like a larger one.

One should not choose $\lambda$ by the left-out error and then report this same error as the grade. The smallest of many numbers is a little too good by luck.

## Afterwards

<details>
<summary>What is the left-out error of an example?</summary>

The difference between its target and the prediction of a model that was fitted without it.

</details>

<details>
<summary>Why does the error on the training points say nothing about the best $\lambda$?</summary>

It is smallest for $\lambda \to 0$, where the curve runs through every point, noise and all.

</details>

<details>
<summary>How many fits does the left-out error take in kernel ridge regression?</summary>

One. Each error is $a_i$ divided by the diagonal entry $i$ of $(K + \lambda I)^{-1}$.

</details>
