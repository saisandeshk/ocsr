---
name: vision-ddpm-sampling-step
title: Out of the noise, step by step (DDPM sampling)
tags: [diffusion, generative-models, sampling]
difficulty: Advanced
---

## Statement

A network can say which noise is in a picture. How does one make a new picture with that? Start from pure noise, ask the network, take a *little* of the noise away, and repeat it a thousand times. There is one strange detail: after each step, fresh noise is added again.

One step leads from $x_t$ to $x_{t-1}$:

$$x_{t-1} = \frac{1}{\sqrt{1 - \beta_t}} \left( x_t - \frac{\beta_t}{\sqrt{1 - \bar\alpha_t}}\; \hat\varepsilon \right) + \sqrt{\beta_t}\; z$$

$\hat\varepsilon$ is the guess of the network, $z$ is fresh noise, and $\bar\alpha_t = (1 - \beta_0) \cdots (1 - \beta_t)$. In the last step, $t = 0$, nothing is added.

- `ddpm_step(x_t, eps_pred, t, betas, alpha_bars, z)` is this one step. All pictures have the same shape.
- `sample(predict, betas, shape, rng)` makes pictures of the given shape. It starts from noise and takes the steps $T - 1, \dots, 1, 0$. `predict(x, t)` is the network.

The starter brings `best_predictor(data, alpha_bars)` along: the [perfect network](vision-noise-prediction-loss) for a small training set. So you can see where the way leads without training anything.

### Example

Four points in the plane play the training pictures, and one of them is there three times. 1000 walks out of the noise all end on one of the points, and the frequent one is hit three times as often as the others.

```python
data = np.array([[2, 2], [2, 2], [2, 2], [-2, 2], [-2, -2], [2, -2]], dtype=float)
betas = np.linspace(0.0001, 0.02, 1000)
predict = best_predictor(data, np.cumprod(1 - betas))
x = sample(predict, betas, (1000, 2), np.random.default_rng(0))
places, counts = np.unique(x.round(6) + 0.0, axis=0, return_counts=True)
for place, count in zip(places, counts):
    print(place, count)
```

```text output
[-2. -2.] 164
[-2.  2.] 159
[ 2. -2.] 170
[2. 2.] 507
```

### Rules

- `sample` draws with `rng.normal(size=shape)`: once for the start, and then once in every step except the last, in this order.
- In step 0, `ddpm_step` ignores `z`. It may be `None` there.
- `predict` is called once in each step.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from the end to the front</summary>

The steps go downward and include 0. `reversed(range(T))` counts like that.

</details>

<details>
<summary>Hint 2: nothing to draw at the end</summary>

If the last step drew noise too, the numbers of the generator would be used up in another order in the next call. Draw only if $t > 0$.

</details>

## Theory

### Where the formula comes from

Suppose for a moment that the clean picture $x$ were known. Then the picture one step earlier has a normal distribution, given $x_t$ and $x$: it must fit both the way from $x$ to $x_{t-1}$ and the small step from there to $x_t$. Multiplying the two densities gives its mean, a weighted sum of $x$ and $x_t$. Now replace the unknown $x$ by the guess that belongs to $\hat\varepsilon$. After some lines, the weights combine to the short form above.

For a small step, this is no approximation in the end: with small enough $\beta_t$, the steps back are normal distributions too, and only their mean has to be learned.

### Why noise is added again

Take data that are normally distributed with variance 1. Then $x_t$ has the variance 1 at every step, and the perfect guess is $\sqrt{1 - \bar\alpha_t}\; x_t$. Put this into the formula without $z$: each step multiplies $x$ by $\sqrt{1 - \beta_t}$, and all of them together by 0.006. Everything collapses to the mean. With the fresh noise, the variance is $(1 - \beta_t) + \beta_t = 1$ after each step.

The guess always points to the *mean* of what is possible. Following only the mean leads to the average picture. The noise makes the walk decide.

## Explanation

The counts of the example are the point. A generative model has to do more than produce good pictures. It must produce them as often as they occur. The walk does this without knowing any frequencies: they are hidden in the guesses, since the place that three pictures share pulls three times as strongly.

Two variances for the fresh noise are common: $\beta_t$, as here, and a slightly smaller one, $\beta_t (1 - \bar\alpha_{t-1}) / (1 - \bar\alpha_t)$. With a thousand steps the difference is hard to see. With few steps, both are bad, and [another way back](vision-ddim-sampling-step) is better.

In the last step the noise is left out because nobody would take it away any more. Forgetting this gives pictures with a fine grain.

The price of this method is that the network runs a thousand times for one picture.

## Afterwards

<details>
<summary>How does a diffusion model make a picture?</summary>

It starts from pure noise. In each step, the network guesses the noise in it, a small part of that is taken away, and a little fresh noise is added. After the last step the picture is clean.

</details>

<details>
<summary>What happens if no fresh noise is added on the way?</summary>

Every guess points to the mean of all pictures that are possible. Without noise, the walk follows the mean and ends near the average picture.

</details>

<details>
<summary>Why does the last step add no noise?</summary>

No step follows that could take it away. It would stay in the picture as grain.

</details>
