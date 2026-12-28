---
name: data-science-skew-transforms
title: Back from the logarithm, and too low (skewed targets)
tags: [data-preparation, regression]
difficulty: Intermediate
---

## Statement

Incomes, prices and waiting times have a long tail to the right: many small values and a few very large ones. A model that is to predict them learns better on their logarithm, where the tail is gone. At the end one turns the predictions back with $e^z$, and every single one looks sensible. Only their sum is too low by a quarter.

The reason: in the logarithm, the model has learned the mean, and the mean of a logarithm, turned back, is not the mean. It is a kind of median. Half of all values are above it, and some of them far above.

![Incomes and their logarithms, with the mean of the logarithms turned back](plot.svg)

Naihua Duan found a remedy in 1983 that needs no assumption about the shape. Look at the residuals $r_i = \ln y_i - \hat z_i$ of the training data, turn each of them back, and take the mean. All predictions are multiplied with this factor:

$$\hat y = e^{\hat z} \cdot \frac1N \sum_{i=1}^{N} e^{r_i}$$

Write two functions.

- `skewness(x)` returns how lopsided the values are: the mean of $\left((x_i - \bar x) / s\right)^3$, with the standard deviation $s$ (divided by $N$). It is 0 for symmetric values and positive for a tail to the right.
- `predict(z, train_z, train_y)` returns the corrected predictions, $(M,)$, for predicted logarithms `z`, $(M,)$. `train_z` are the predicted logarithms for the training data, $(N,)$, and `train_y` the true values themselves, $(N,)$.

### Example

A model that knows the mean of the logarithms and nothing else.

```python
rng = np.random.default_rng(0)
y = rng.lognormal(mean=8, sigma=0.8, size=20_000)
print("skewness:", round(skewness(y), 2), "and of the logarithms:",
      round(skewness(np.log(y)), 2))
z = np.full(len(y), np.log(y).mean())
for name, p in (("turned back", np.exp(z)), ("corrected", predict(z, z, y))):
    print(f"{name:12} {p[0]:7.0f}, sum {p.sum() / y.sum():.2f} of the true one,"
          f" {np.mean(y > p):.2f} of all are above it")
```

```text output
skewness: 3.3 and of the logarithms: -0.02
turned back     2992, sum 0.73 of the true one, 0.50 of all are above it
corrected       4102, sum 1.00 of the true one, 0.35 of all are above it
```

### Rules

- `train_y` holds the values and not their logarithms. All are above 0.
- `x` has at least two different values.

### Hints

<details>
<summary>Hint 1: two scales</summary>

`z` and `train_z` are on the scale of the logarithms, `train_y` is not. A residual needs both on the same scale.

</details>

<details>
<summary>Hint 2: one factor for all</summary>

The mean of $e^{r_i}$ is a single number. It is always at least 1 if the mean of the residuals is 0.

</details>

## Theory

### The mean does not go through a curve

For a curve that bends upwards, such as $e^z$, the mean of the turned back values is larger than the turned back mean. Take the logarithms 0 and 2: their mean is 1, and $e^1 = 2.7$. But the values themselves are 1 and 7.4, with the mean 4.2. This is *Jensen's inequality*.

If the logarithms are normal with the spread $\sigma$, the factor that is missing is $e^{\sigma^2 / 2}$. For $\sigma = 0.8$, that is 1.38. The method of Duan finds nearly the same number without knowing that it is a normal distribution.

### Which one is wanted?

$e^{\hat z}$ is a good answer to "what does a typical household earn?", since half are below and half above. For "how much will all of them pay together?" it is wrong. So one has to know the question first. A model that was trained with absolute errors predicts a median by itself, one that was trained with squared errors a mean.

## Explanation

The factor assumes that the residuals scatter equally everywhere. If the incomes of older people scatter more than those of younger ones, one factor for all is too large for some and too small for others. Then one calculates it for each group.

For counts with zeros, `np.log1p`, the logarithm of $1 + y$, is common, with `np.expm1` for the way back. The same correction is needed there.

Another way avoids the whole trouble: a model that predicts the logarithm of the *mean* directly, such as a Poisson or Gamma regression. Gradient boosting has such losses built in.

## Afterwards

<details>
<summary>A model was trained on the logarithm of prices. Why is the sum of its predictions too low after turning them back?</summary>

It has learned the mean of the logarithms. Turned back, that is about the median, and with a long tail to the right the mean lies above it.

</details>

<details>
<summary>How can this be corrected without knowing the distribution?</summary>

Turn the residuals of the training data back, take their mean, and multiply all predictions with it.

</details>
