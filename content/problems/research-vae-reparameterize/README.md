---
name: research-vae-reparameterize
title: Roll the dice outside (the reparameterization trick)
tags: [generative-models, gradients, vae]
difficulty: Advanced
---

## Statement

In the middle of a [variational autoencoder](dl-generative-vae), a number is drawn: $z$ from a normal distribution whose mean $\mu$ and spread $\sigma$ come from the encoder. The loss $f(z)$ is computed from it. How should $\mu$ and $\sigma$ change so that the loss falls? The derivative of a dice roll does not exist. The way out is to roll the dice elsewhere: draw $\varepsilon$ from the plain normal distribution, and compute

$$z = \mu + \sigma\, \varepsilon, \qquad \sigma = e^{\text{logvar} / 2}$$

Now $z$ is an ordinary function of $\mu$ and of the logarithm of the variance, and the chain rule goes through.

There is another way, which needs no derivative of $f$ and is much older. It asks which draws were good, and makes them more likely:

$$\frac{\partial}{\partial \mu} \mathbb{E}[f(z)] = \mathbb{E}\left[ f(z)\, \frac{\varepsilon}{\sigma} \right], \qquad \frac{\partial}{\partial\, \text{logvar}} \mathbb{E}[f(z)] = \mathbb{E}\left[ f(z)\, \frac{\varepsilon^2 - 1}{2} \right]$$

Both are right on average. Write both and see which one you would rather use. `mu` and `logvar` are numbers, and `eps` holds the draws, $(\dots, S)$. All means go over the last axis.

- `through_the_draw(df, mu, logvar, eps)`: the first way. `df` is the derivative $f'$, and works on arrays. Return the pair of the estimates for $\mu$ and for logvar, each of the shape $(\dots)$.
- `by_score(f, mu, logvar, eps)`: the second way, with $f$ itself. Return the same kind of pair.

### Example

The loss is $(z - 3)^2$, and $z$ starts around 0 with $\sigma = 1$. The true derivatives are $-6$ and $1$. Each of 10,000 estimates uses 10 draws.

```python
eps = np.random.default_rng(0).normal(size=(10_000, 10))
f, df = lambda z: (z - 3) ** 2, lambda z: 2 * (z - 3)
for way, h in ((through_the_draw, df), (by_score, f)):
    for estimates in way(h, 0.0, 0.0, eps):
        print(f"{way.__name__:17} mean {estimates.mean():5.2f}  "
              f"spread {estimates.std():.2f}")
```

```text output
through_the_draw  mean -6.00  spread 0.63
through_the_draw  mean  1.00  spread 1.05
by_score          mean -6.02  spread 4.74
by_score          mean  1.03  spread 4.45
```

The first way needs far fewer draws for the same certainty.

### Rules

- The second number of each pair is the derivative with respect to the logarithm of the *variance*, not to $\sigma$.
- `eps` may have one axis or more. With one axis, the results are single numbers.
- `eps` is not changed.

### Hints

<details>
<summary>Hint 1: the chain rule, twice</summary>

How much does $z$ change if $\mu$ grows a little? And if logvar grows a little? The second answer contains $\varepsilon$.

</details>

<details>
<summary>Hint 2: the derivative of the root</summary>

$\sigma = e^{\text{logvar}/2}$, so its derivative with respect to logvar is $\sigma / 2$.

</details>

## Theory

### Where the second way comes from

Write the mean as an integral, $\int p(z)\, f(z)\, dz$. Only $p$ depends on $\mu$. With $\partial p = p \cdot \partial \ln p$, the derivative is again a mean:

$$\int p(z)\, f(z)\, \frac{\partial \ln p(z)}{\partial \mu}\, dz, \qquad \frac{\partial \ln p(z)}{\partial \mu} = \frac{z - \mu}{\sigma^2} = \frac{\varepsilon}{\sigma}$$

The factor $\partial \ln p$ is called the *score*. Nothing is asked of $f$: it may have steps, or be the opinion of a person.

### Why it scatters so much

It only sees how *large* $f$ is at the places that were drawn. Add 1000 to the loss: the derivative is the same, but each estimate now contains 1000 times a random number. On average this is 0, and in a single estimate it drowns everything. The first way sees the *slope* of $f$ in each place, and a constant has none.

## Explanation

In the example, the estimates for $\mu$ scatter 7.5 times as much. The spread falls with the root of the number of draws, so the second way needs 56 times as many for the same certainty. A VAE gets by with a single draw for each picture because it uses the first way.

In PyTorch, the code is one line, `z = mu + torch.exp(0.5 * logvar) * torch.randn_like(mu)`, and `backward()` does the rest. `torch.distributions` has two functions for drawing: `rsample` lets the gradient through, and `sample` does not. If the encoder does not learn, look which one was used.

The second way has its place where the first does not work: if $z$ is a word, a move in a game, or any other choice that cannot be shifted by a small amount. There it is called [REINFORCE](rl-policy-gradient), and most of the work goes into taming its spread, for example by subtracting a baseline from $f$.

## Afterwards

<details>
<summary>How does the gradient get past a random draw in a VAE?</summary>

The random number comes from outside, from a plain normal distribution. The code is the mean plus the deviation times this number, and that is an ordinary function with a derivative.

</details>

<details>
<summary>When do you need the other way, which multiplies the loss by the score?</summary>

If the draw is a choice between separate things, such as words or moves, or if the loss has no derivative.

</details>

<details>
<summary>What happens to the two estimates if you add a large constant to the loss?</summary>

The one through the draw stays the same, because a constant has no slope. The one with the score is still right on average, but scatters far more.

</details>
