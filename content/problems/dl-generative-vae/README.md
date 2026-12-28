---
name: dl-generative-vae
title: Explain the picture, and stay close to plain noise (variational autoencoder)
tags: [generative-models, probability, vae]
difficulty: Advanced
---

## Statement

A model that makes pictures from random numbers $z$ should give a high probability to the pictures that exist. For one picture $x$, this probability is a sum over every $z$ that could have led to it, and nobody can compute it. A *variational autoencoder* finds a number below it that can be computed, and pushes this number up. Its encoder looks at $x$ and says which $z$ come into question: a normal distribution with the mean $\mu$ and the variance $\sigma^2$, for each of the $L$ numbers of $z$. Then

$$\ln p(x) \;\ge\; \underbrace{\mathbb{E}_z \left[ \ln p(x \mid z) \right]}_{\text{explain the picture}} \;-\; \underbrace{\text{KL}\left(\mathcal{N}(\mu, \sigma^2)\, \|\, \mathcal{N}(0, 1)\right)}_{\text{stay close to plain noise}}$$

The right side is called the ELBO, the *evidence lower bound*.

- `kl_to_normal(mu, logvar)` returns the second term, $(N,)$, for `mu` and `logvar` of the shape $(N, L)$. `logvar` is $\ln \sigma^2$. For each example it is a sum over the $L$ numbers:

$$\text{KL} = \frac{1}{2} \sum_{l=1}^{L} \left( \mu_l^2 + \sigma_l^2 - 1 - \ln \sigma_l^2 \right)$$

- `log_likelihood(x, x_hat, sigma)` is $\ln p(x \mid z)$ if the decoder says `x_hat` and every pixel is spread around it with the deviation `sigma`. The arrays are $(\dots, D)$, and the sum over the $D$ pixels has the shape $(\dots)$:

$$-\sum_{d=1}^{D} \left( \frac{(x_d - \hat{x}_d)^2}{2 \sigma^2} + \ln \sigma + \frac{1}{2} \ln 2\pi \right)$$

- `elbo(x, mu, logvar, decode, sigma, eps)` returns the bound for each example, $(N,)$. `eps` is $(S, N, L)$, noise for $S$ draws. The first term is the mean over the draws $z = \mu + \sigma_z \cdot \varepsilon$, where $\sigma_z$ comes from `logvar`. `decode` turns $(\dots, L)$ into $(\dots, D)$.

### Example

A model so small that $\ln p(x)$ is known: one number $z$, and the picture is $2z$ plus noise. Four encoders for the picture $x = 1$. The last one says exactly what $z$ can have been, and its bound is the true value.

```python
x, decode, sigma = np.array([[1.0]]), lambda z: 2 * z, 0.5
eps = np.random.default_rng(0).normal(size=(200_000, 1, 1))
encoders = {"plain noise": (0, 1), "too sure": (0.5, 0.001),
            "wrong place": (-0.3, 0.06), "exact": (8 / 17, 1 / 17)}
for name, (mu, var) in encoders.items():
    mu, logvar = np.array([[mu]]), np.log([[var]])
    print(f"{name:12} KL {kl_to_normal(mu, logvar)[0]:.2f}",
          f"bound {elbo(x, mu, logvar, decode, sigma, eps)[0]:.2f}")
print("ln p(x)", round(-1 / (2 * 4.25) - np.log(2 * np.pi * 4.25) / 2, 2))
```

```text output
plain noise  KL 0.00 bound -10.24
too sure     KL 3.08 bound -3.31
wrong place  KL 0.98 bound -6.81
exact        KL 1.06 bound -1.76
ln p(x) -1.76
```

### Rules

- Both terms are sums over their numbers, not means. Only the draws are averaged.
- `x` is $(N, D)$, the same for all draws.
- Write it without loops. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which axis is which?</summary>

`eps` has the draws in front: $(S, N, L)$. `mu` has $(N, L)$. What is the shape of `mu + ... * eps`? And that of the log-likelihood of all draws?

</details>

<details>
<summary>Hint 2: the deviation from the logarithm of the variance</summary>

$\sigma^2 = e^{\text{logvar}}$. So $\sigma$ is $e$ to the power of what?

</details>

## Theory

### Why it is a bound

By Bayes' rule, $p(x) = p(x \mid z)\, p(z) / p(z \mid x)$, for every $z$. Take the logarithm, put the encoder's distribution $q(z)$ in twice, and take the mean over $z$ from $q$:

$$\ln p(x) = \mathbb{E}_q[\ln p(x \mid z)] - \text{KL}(q \,\|\, p(z)) + \text{KL}(q \,\|\, p(z \mid x))$$

The last term is never negative, so without it the rest can only be smaller. And it says how much is lost: the distance between what the encoder believes about $z$ and what is true. An exact encoder loses nothing. Pushing the bound up therefore does two things at once: the pictures become more probable, and the encoder more honest.

### Two forces

The first term wants $\mu$ to be different for each picture and $\sigma$ to be small, so that the decoder knows which picture is meant. The second one wants $\mu = 0$ and $\sigma = 1$ for all of them. The compromise: similar pictures get overlapping clouds of $z$. This is why one can draw a $z$ from plain noise later and get a sensible picture.

## Explanation

The sums matter. Many programs take the mean over the pixels in the first term and the sum over $z$, or the mean, in the second. For a picture with 784 pixels, the first term is then 784 times too weak, the KL term wins, and the encoder says "plain noise" for every picture. The decoder learns to ignore $z$. This is *posterior collapse*, and it often is nothing but a wrong mean.

`sigma` has the same effect. A small one makes every pixel count more. Dropping it and writing a plain squared error means $\sigma = 0.71$. For pixels between 0 and 1 this is very generous, and the pictures get blurred. In a *beta-VAE* the KL term gets a factor on purpose.

The encoder gives the logarithm of the variance because a network can say any number, and a variance must be positive.

For the training, one draw per picture is enough. The mean over the batch smooths the rest. How the gradient gets through the draw is [a trick of its own](research-vae-reparameterize).

## Afterwards

<details>
<summary>What are the two terms in the loss of a VAE for?</summary>

The first one asks that the picture can be explained from its code. The second one keeps the codes close to plain noise, so that one can draw codes later and decode them.

</details>

<details>
<summary>How far is the bound below the true logarithm of the probability?</summary>

By the KL divergence between the encoder's distribution and the true one of z, given the picture. With an exact encoder, they are equal.

</details>

<details>
<summary>What happens if you average the squared error over the pixels, but sum the KL term?</summary>

The first term gets far too weak. The encoder says plain noise for every picture, and the decoder learns to ignore the code.

</details>
