---
name: vision-noise-schedules
title: How fast should a picture drown? (noise schedules)
tags: [diffusion, generative-models]
difficulty: Intermediate
---

## Statement

A diffusion model learns to take noise out of pictures. To make training material, noise is mixed into good pictures in $T$ small steps. In step $t$, a share $\beta_t$ of what is there is replaced by fresh noise. Of the original picture, this much of the variance is left after step $t$:

$$\bar\alpha_t = (1 - \beta_0)(1 - \beta_1) \cdots (1 - \beta_t)$$

It starts near 1 and has to end near 0. *How* it falls is the schedule. If it falls too fast, the model spends most of its training on pictures in which nothing can be seen any more.

- `alpha_bars(betas)` returns $\bar\alpha_0, \dots, \bar\alpha_{T-1}$ for `betas`, $(T,)$.
- `cosine_alpha_bars(T, s=0.008)` gives a schedule that says directly how $\bar\alpha$ should fall:

$$\bar\alpha_t = \frac{f(t + 1)}{f(0)}, \qquad f(u) = \cos^2\left( \frac{u / T + s}{1 + s} \cdot \frac{\pi}{2} \right)$$

- `betas_from(bars, largest=0.999)` goes the other way: which $\beta_t$ lead to these $\bar\alpha_t$? The model that takes the steps back needs them. What is above `largest` is cut off there.

All of them return arrays of the shape $(T,)$. `linear_betas(T, start, end)` is there for you: $\beta$ grows in equal steps, as in the first of these models.

### Example

1000 steps of both. After how many of them is more than half of the variance still picture, and after how many less than 1%? The last line shows four $\beta_t$ of the cosine.

```python
linear = alpha_bars(linear_betas(1000, 0.0001, 0.02))
cosine = cosine_alpha_bars(1000)
for name, bars in (("linear", linear), ("cosine", cosine)):
    half, little = (bars > 0.5).sum(), (bars < 0.01).sum()
    print(f"{name} {half} above a half, {little} below 1%, last {bars[-1]:.6f}")
print(betas_from(cosine)[[0, 500, 998, 999]].round(5))
```

```text output
linear 259 above a half, 327 below 1%, last 0.000040
cosine 496 above a half, 65 below 1%, last 0.000000
[4.00e-05 3.16e-03 7.50e-01 9.99e-01]
```

With the linear schedule, every third step belongs to pictures that are practically pure noise.

### Rules

- For the first step, $\beta_0 = 1 - \bar\alpha_0$, because nothing is lost before it.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a running product</summary>

NumPy has the running sum, `np.cumsum`. It has the same for products.

</details>

<details>
<summary>Hint 2: from the products back to the factors</summary>

$\bar\alpha_t$ is $\bar\alpha_{t-1}$ times one more factor. How do you get this factor out of the two? The first $\bar\alpha$ has no neighbor before it. Which number would stand there?

</details>

## Theory

### Why the variance stays 1

One step makes $x_t = \sqrt{1 - \beta_t}\, x_{t-1} + \sqrt{\beta_t}\, \varepsilon$ with fresh noise $\varepsilon$ of variance 1. If $x_{t-1}$ has the variance 1, then $x_t$ has $(1 - \beta_t) + \beta_t = 1$ as well. The picture is made a little weaker, and exactly this much noise comes in. Without the first root, the numbers would grow with each step.

### Signal against noise

After step $t$, the picture has the variance $\bar\alpha_t$ and the noise $1 - \bar\alpha_t$. The *signal-to-noise ratio* is $\bar\alpha_t / (1 - \bar\alpha_t)$. A schedule is nothing but a curve of this ratio, and two schedules with the same curve teach the same.

For large pictures, the same ratio destroys less. Neighboring pixels are nearly equal, so an eye, or a network, can take the mean over many of them, and the noise cancels. This is why models for large pictures use schedules with more noise.

## Explanation

The number of steps with $\bar\alpha > 0.5$ says how much of the training deals with details, and the number with $\bar\alpha < 0.01$ how much of it is nearly wasted. The cosine falls slowly at both ends and evenly in between.

Look at the last numbers. After the last linear step, $\bar\alpha = 0.00004$, and its root is 0.006. A little of the picture shines through, above all its mean brightness. In use, the model starts from *pure* noise, whose mean is 0. So it has learned to expect a hint that is not there, and it hardly ever makes pictures that are completely dark or completely bright. Newer schedules end at exactly 0.

With the cosine, the last factor is so small that $\beta$ would be 1. The step back divides by $\sqrt{1 - \beta}$, and that is why there is a largest value.

## Afterwards

<details>
<summary>What does the number written as alpha with a bar say?</summary>

Which share of the variance of the noisy picture still comes from the original one. The rest is noise.

</details>

<details>
<summary>Why is the picture multiplied by a number below 1 in each step, before noise is added?</summary>

So that the variance stays 1. The picture loses as much as the noise brings.

</details>

<details>
<summary>What is the weakness of the linear schedule with 1000 steps?</summary>

A third of its steps lie where less than 1% of the variance is picture. The model practices there on what is almost pure noise.

</details>
