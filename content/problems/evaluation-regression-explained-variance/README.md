---
name: evaluation-regression-explained-variance
title: Shifted, stretched, or scattered? (explained variance)
tags: [evaluation, regression, statistics]
difficulty: Intermediate
---

## Statement

Three thermometers have the same mean squared error. The first always shows two degrees too much. The second exaggerates: it is too high when it is warm and too low when it is cold. The third trembles. The first two can be repaired with a pencil, and the third one belongs in the bin. One number cannot tell them apart, but it can be split into three parts that do.

With the means $\bar y$ and $\bar p$ of truth and prediction, their standard deviations $\sigma_y$ and $\sigma_p$, and their correlation $r$, the mean squared error is exactly

$$\frac{1}{N} \sum_n (p_n - y_n)^2 = \underbrace{(\bar p - \bar y)^2}_{\text{shift}} + \underbrace{(\sigma_p - r\, \sigma_y)^2}_{\text{stretch}} + \underbrace{(1 - r^2)\, \sigma_y^2}_{\text{scatter}}$$

- `split_error(y, p)` returns the three parts `(shift, stretch, scatter)` as floats. `y` holds the truth and `p` the predictions, both $(N,)$.
- `explained_variance(y, p)` returns the score that libraries offer under this name, as a `float`. It is blind for the shift:

$$1 - \frac{\text{Var}(y - p)}{\text{Var}(y)}$$

### Example

Four thermometers, all with an error of about 4, and the last one with a bit of everything. The columns are the error, its three parts, the explained variance, and [$R^2$](evaluation-regression-r2-score).

```python
rng = np.random.default_rng(0)
y = 15 + 5 * rng.normal(size=2000)
noise = rng.normal(size=2000)
instruments = {
    "shifted": y + 2,
    "stretched": 15 + 1.4 * (y - 15),
    "scattered": y + 2 * noise,
    "all three": 16 + 1.2 * (y - 15) + 1.4 * noise,
}
for name, p in instruments.items():
    error = np.mean((p - y) ** 2)
    parts = np.round(split_error(y, p), 1) + 0.0
    ev, r2 = explained_variance(y, p), 1 - error / y.var()
    print(f"{name:9}  {error:.1f} ", *parts, f" {ev:.2f} {r2:.2f}")
```

```text output
shifted    4.0  4.0 0.0 0.0  1.00 0.84
stretched  4.0  0.0 4.0 0.0  0.84 0.84
scattered  4.0  0.0 0.5 3.5  0.84 0.84
all three  3.8  0.9 1.6 1.3  0.88 0.85
```

### Rules

- All variances and standard deviations divide by $N$.
- If all predictions are equal, there is no correlation. Take $r = 0$ then, without a warning.
- The truth is not constant. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the correlation</summary>

$r$ is the mean of $(y - \bar y)(p - \bar p)$, divided by $\sigma_y \sigma_p$. Only this division can fail.

</details>

<details>
<summary>Hint 2: check yourself</summary>

The three parts have to add up to the mean squared error, for any `y` and `p`.

</details>

## Theory

### Why it is exactly these three

The error $p - y$ has the mean $\bar p - \bar y$. The mean of its squares is the square of its mean plus its variance, and the variance of a difference is

$$\sigma_p^2 + \sigma_y^2 - 2 r \sigma_p \sigma_y$$

Complete the square in $\sigma_p$: this is $(\sigma_p - r \sigma_y)^2 + (1 - r^2)\, \sigma_y^2$.

### What can be repaired

Replace each prediction by $a + b\, p$ and choose the two numbers as well as possible. That removes the shift and the stretch completely. The scatter stays, since the correlation does not change if one adds a number or multiplies by a positive one. So the scatter is the error of the best repaired version. It says what the instrument really knows.

## Explanation

The explained variance is $1 - \frac{\text{stretch} + \text{scatter}}{\text{Var}(y)}$, and $R^2$ has the shift in it as well. So the first is never smaller than the second, and the difference is $\frac{\text{shift}}{\text{Var}(y)}$. If a report gives the explained variance alone, ask for the mean error too: the shifted thermometer has a perfect 1.00.

The stretch has its smallest value 0 at $\sigma_p = r \sigma_y$, and not at $\sigma_p = \sigma_y$. A good forecast scatters *less* than the truth. The less it knows, the closer it should stay to the mean. A model whose predictions scatter as much as the truth, and that is wrong now and then, exaggerates.

In practice, look at the parts before you change the model. A large shift often means that the world has changed since the training: prices have risen for all houses alike. A new mean repairs that. A large scatter needs better columns.

In [PCA](manifold-pca-explained-variance-ratio) one speaks of explained variance, too, and means something related: the share of the variance that is left when the data are described by a few directions.

## Afterwards

<details>
<summary>Which error does the explained variance not see?</summary>

A constant shift. Predictions that are all two degrees too high can have a score of 1.

</details>

<details>
<summary>Which parts of the squared error can be repaired without a new model?</summary>

The shift and the stretch, with two numbers: add one and multiply by one. The scatter stays.

</details>

<details>
<summary>Should good predictions scatter as much as the truth?</summary>

No, less. By the factor of their correlation with the truth.

</details>
