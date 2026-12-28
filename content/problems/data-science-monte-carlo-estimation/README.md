---
name: data-science-monte-carlo-estimation
title: Throw darts until the answer is good enough
tags: [math, probability, simulation]
difficulty: Intermediate
---

## Statement

Throw darts at random into a square, and count those that hit the quarter circle in it. The share is $\pi / 4$, more or less. *Monte Carlo* methods answer hard questions in this way. An answer of this kind is worth little without its error: is it 3.14, or 3.1 give or take a lot?

The spread of the single results tells it. If $n$ results have the mean $m$ and the standard deviation $s$, then $m$ is typically off by the *standard error*

$$\frac{s}{\sqrt{n}}, \qquad s^2 = \frac{1}{n-1} \sum_i (z_i - m)^2 = \frac{1}{n-1} \Big( \sum_i z_i^2 - n\, m^2 \Big)$$

So one need not guess how many darts to throw. One goes on until the standard error is small enough.

Write `estimate(draw, error, rng, block=10_000)`. `draw(rng, n)` returns $n$ new random results, $(n,)$. Draw one block after the other, and stop after the first one at which the standard error of all results so far is at most `error`. Return a tuple: the mean, the standard error, and the number of results.

### Example

One digit more costs a hundred times as many darts. With a million results per block, the third call would not fit into memory if one kept them all.

```python
def dart(rng, n):
    x, y = rng.random(n), rng.random(n)
    return 4.0 * (x**2 + y**2 < 1)

for error in (0.1, 0.01, 0.001):
    m, off, n = estimate(dart, error, np.random.default_rng(1), block=1000)
    print(round(m, 4), round(off, 5), n)
```

```text output
3.128 0.05225 1000
3.1499 0.00996 27000
3.1423 0.001 2696000
```

### Rules

- Call `draw(rng, block)` once for each block, with `block` at least 2.
- Do not keep the results. Three numbers are enough: how many there are, their sum, and the sum of their squares.
- Rounding can make the bracket a little negative if all results are equal. The standard error is then 0.
- The mean and the standard error are of the type `float`, and the number is an `int`. The tests allow a relative error of `1e-6`.

### Hints

<details>
<summary>Hint 1: what to keep</summary>

After a block, which three numbers have to be updated? How do mean and spread follow from them?

</details>

<details>
<summary>Hint 2: when to stop</summary>

The question comes after each block, never before the first one. How do you write a loop with its test at the end?

</details>

## Theory

### Why the error falls with the root of n

The sum of $n$ independent results has $n$ times the variance of one. Dividing by $n$ divides the variance by $n^2$. So the variance of the mean is $s^2 / n$, and its root is $s / \sqrt{n}$. For ten times the precision, one needs a hundred times the work.

For $\pi$, a result is 4 with the probability $\pi/4$ and 0 otherwise, which gives $s = \sqrt{\pi (4 - \pi)} \approx 1.64$. For an error of 0.001 this takes $(1.64 / 0.001)^2 \approx 2.7$ million darts.

### The second form of the variance

$$\sum (z_i - m)^2 = \sum z_i^2 - 2m \sum z_i + n m^2 = \sum z_i^2 - n m^2$$

since $\sum z_i = n m$. The left form needs all results after $m$ is known. The right one can be computed on the way.

## Explanation

For $\pi$, this is a poor method: there are series that give a thousand digits in no time. Its strength is that the error does not depend on the dimension. A grid with 10 points along each axis has $10^{20}$ points in 20 dimensions. Random points are as good there as in two dimensions, for the same $s$.

The true value lies within one standard error in about 68% of the runs, and within two in 95%. So "3.142, standard error 0.001" does not mean that the third digit is certain.

The difference of two large numbers loses digits. If the results are near a million and spread by 1, the right form fails. Programs then use *Welford's method*, which updates the mean and the sum of squared deviations directly.

If a large $s$ is the trouble, one should not only throw more darts but better ones. [Importance sampling](data-science-importance-sampling) draws more often where it matters.

## Afterwards

<details>
<summary>What is the standard error of a mean?</summary>

The typical distance of the mean from the true value: the standard deviation of single results divided by $\sqrt{n}$.

</details>

<details>
<summary>How much more work is one more decimal digit with random draws?</summary>

A hundred times as much.

</details>

<details>
<summary>When are random points better than a regular grid?</summary>

In many dimensions. The number of grid points explodes with the dimension, and the error of a random mean does not depend on it.

</details>
