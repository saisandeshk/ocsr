---
name: problem-20-mle-of-gaussian-mean
title: Three scales, one weight
tags: [math, statistics, likelihood, normal-distribution]
difficulty: Intermediate
---

## Statement

You weigh a parcel on three scales. The first one errs by about 10 grams, the second by 2, the third by 50. They show 512, 504 and 450. The plain mean is 488.7, and it is a bad answer: the worst scale has pulled it down as much as the best one holds it up. How much should each one count?

Let the errors be normally distributed, with the standard deviation $\sigma_n$ for the scale $n$. If the true weight is $\mu$, the density of what the scales show is

$$\prod_{n=1}^{N} \frac{1}{\sigma_n \sqrt{2\pi}}\, e^{-(x_n - \mu)^2 / (2 \sigma_n^2)}$$

The best estimate is the $\mu$ that makes this largest.

Write `best_estimate(values, sds)`. `values` and `sds` are $(N,)$, the $x_n$ and the $\sigma_n$. Return a pair of `float`: the best $\mu$, and the standard deviation of this estimate, which says how far it is off itself.

### Example

The good scale decides, and the others help a little. The estimate is better than the best single scale.

```python
values, sds = np.array([512.0, 504.0, 450.0]), np.array([10.0, 2.0, 50.0])
mean, sd = best_estimate(values, sds)
print(round(mean, 2), round(sd, 3))
print(best_estimate(np.array([1.0, 2.0, 6.0]), np.array([3.0, 3.0, 3.0])))
```

```text output
504.22 1.96
(3.0, 1.7320508075688774)
```

### Rules

- The errors are independent, and all `sds` are above 0.
- There is a formula. Do not search.
- The arrays may hold whole numbers, and are not changed.

### Hints

<details>
<summary>Hint 1: from the product to a sum</summary>

Take the logarithm. Which part depends on $\mu$? Making it largest means making a sum of squares smallest. What stands in front of each square?

</details>

<details>
<summary>Hint 2: how sure is it?</summary>

The estimate is a sum of the values, each times a fixed number. Variances of independent numbers add up, and a factor in front counts squared.

</details>

## Theory

### The weights

The logarithm of the product is, up to terms without $\mu$,

$$\ell(\mu) = -\sum_n \frac{(x_n - \mu)^2}{2 \sigma_n^2}$$

Its derivative is $\sum_n (x_n - \mu) / \sigma_n^2$. Set it to zero, and write $w_n = 1 / \sigma_n^2$:

$$\hat\mu = \frac{\sum_n w_n x_n}{\sum_n w_n}$$

So each value counts with the inverse of its variance. If all scales are equally good, the $w_n$ cancel, and what is left is the plain mean. That is why the mean is the right thing to compute for errors of one size, and minimizing squared errors is maximum likelihood for normal errors.

### Its own error

With $W = \sum_n w_n$, the variance of $\hat\mu$ is

$$\sum_n \Big( \frac{w_n}{W} \Big)^2 \sigma_n^2 = \frac{1}{W^2} \sum_n w_n = \frac{1}{W}$$

The $w_n$ measure how much one knows, and knowledge adds up. For $N$ equally good scales, this gives the well-known $\sigma / \sqrt{N}$.

## Explanation

The second scale is five times as precise as the first and counts 25 times as much. Still, the first one is no waste: 1.961 is less than 2. A measurement can only help, if one knows how bad it is.

The result is again a value with a standard deviation. So one can combine it with the next measurement, in the same way, and need not keep the old ones. A robot that estimates its position does this many times per second. This is the heart of the Kalman filter.

[Prior knowledge](problem-21-map-bernoulli-estimate) can come in as one more measurement: "parcels of this kind weigh 500 grams, give or take 30."

The formula trusts the $\sigma_n$. If a scale claims 2 grams and is off by 50, it ruins the result. For errors with rare large outliers, the median is the better choice: it belongs to another distribution of errors, with thicker ends.

## Afterwards

<details>
<summary>With which weights do you average measurements of different precision?</summary>

With the inverse of their variances, $1/\sigma^2$.

</details>

<details>
<summary>Under which assumption is the plain mean the maximum likelihood estimate?</summary>

Independent normal errors, all with the same standard deviation.

</details>

<details>
<summary>How precise is the weighted mean?</summary>

Its variance is 1 divided by the sum of all $1/\sigma_n^2$. It is smaller than that of the best single measurement.

</details>
