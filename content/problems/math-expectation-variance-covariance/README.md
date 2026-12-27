---
name: math-expectation-variance-covariance
title: The same loss on average, and two very different games
tags: [math, probability, statistics]
difficulty: Beginner
---

## Statement

At roulette, you can bet on red or on a single number. Both bets lose 2.7 cents per euro on average. Yet one evening is calm, and the other one wild. Two numbers describe this: what happens on average, and how far the results lie from it.

The average of a random value is its *expectation*, in which each value counts as much as it is likely. The *variance* is again an average: that of the squared distance from the expectation.

$$E[X] = \sum_i p_i x_i, \qquad \text{Var}(X) = E\big[(X - E[X])^2\big]$$

For $n$ pairs of measured values, each pair counts $\frac{1}{n}$. The average of the *product* of the two distances is the *covariance*. It is positive if $x$ and $y$ tend to be large together. Divided by both standard deviations, it becomes the *correlation*, which has no unit and lies between $-1$ and 1.

$$\text{cov}(x, y) = \frac{1}{n} \sum_i (x_i - \bar x)(y_i - \bar y), \qquad r = \frac{\text{cov}(x, y)}{\sigma_x \sigma_y}$$

Write four functions. All return a `float`.

`expectation(values, probabilities)` and `variance(values, probabilities)` take two arrays $(K,)$.

`covariance(x, y, ddof=0)` and `correlation(x, y)` take two arrays $(n,)$ of measured values. `covariance` divides by $n - \text{ddof}$.

### Example

One euro on red wins one euro with 18 of 37 numbers. One euro on a single number wins 35. Then a day in a shop: when it is warm, more ice cream is sold.

```python
print(expectation(np.array([1, -1]), np.array([18, 19]) / 37))
print(expectation(np.array([35, -1]), np.array([1, 36]) / 37))
print(variance(np.array([1, -1]), np.array([18, 19]) / 37) ** 0.5)
print(variance(np.array([35, -1]), np.array([1, 36]) / 37) ** 0.5)
warm, sold = np.array([14, 19, 23, 30]), np.array([20, 35, 40, 65])
print(covariance(warm, sold), round(correlation(warm, sold), 3))
```

```text output
-0.027027027027026973
-0.027027027027026973
0.9996347031841584
5.837837837837838
93.75 0.989
```

### Rules

- The probabilities add up to 1.
- `np.cov`, `np.corrcoef`, `np.var` and `np.std` are not allowed.
- For `correlation`, neither `x` nor `y` is constant.
- Arrays may hold whole numbers, and are not changed.

### Hints

<details>
<summary>Hint 1: one function helps the other</summary>

The variance is the expectation of something. Of which values, and with which probabilities?

</details>

<details>
<summary>Hint 2: the correlation</summary>

What is the covariance of `x` with itself?

</details>

## Theory

### The expectation is a point of balance

The distances from the expectation cancel on average: $\sum_i p_i (x_i - E[X]) = E[X] - E[X] = 0$. So the average distance is no measure for the spread. The squares do not cancel. The root of the variance, the *standard deviation*, has the unit of the values again.

### Why the correlation lies between -1 and 1

Take the distances $x_i - \bar x$ as one vector and $y_i - \bar y$ as another. The covariance is their dot product and the variances their squared lengths, all divided by $n$, which cancels. So

$$r = \frac{a \cdot b}{\lVert a \rVert\, \lVert b \rVert}$$

is the [cosine of the angle](linear-algebra-cosine-similarity) between them. It is 1 if one is a positive multiple of the other, so if all points lie on a rising line.

## Explanation

After 100 bets on red, the average loss is 2.70 euros, with a standard deviation of 10. With a single number the loss is the same, and the standard deviation 58. Variances of independent bets add up, so the spread grows with the root of the number of bets, and the loss with the number itself. In the long run the house wins both ways.

`ddof=1` is for guessing the variance of a whole population from a sample. The distances are measured from the mean of the same sample, which lies closer to its own values than the true mean does. So the sum of squares is a little too small on average, by exactly the factor $\frac{n-1}{n}$. In the correlation the factor cancels.

The covariance of 94 in the example says little. Were the temperature given in Fahrenheit, it would be 169. The correlation stays the same.

A correlation of 0 does not mean that the two have nothing to do with each other. For $x = -2, -1, 0, 1, 2$ and $y = x^2$, it is 0. It sees only straight lines.

## Afterwards

<details>
<summary>What is the variance, in words?</summary>

The average squared distance from the expectation.

</details>

<details>
<summary>How do covariance and correlation differ?</summary>

The correlation is the covariance divided by both standard deviations. It has no unit and lies between $-1$ and 1.

</details>

<details>
<summary>Two bets have the same expectation. What does the variance tell you in addition?</summary>

How far single results lie from the average, so how wild the game is.

</details>
