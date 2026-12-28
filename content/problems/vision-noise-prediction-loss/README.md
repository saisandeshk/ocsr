---
name: vision-noise-prediction-loss
title: The best guess of the noise is not the noise (the loss of a diffusion model)
tags: [diffusion, generative-models, training]
difficulty: Advanced
---

## Statement

The training of a diffusion model fits into one sentence. Take a picture, mix noise into it, show the result to the network, and ask: which noise was it? The loss is the mean squared error of the answer. How low can this loss get? For a finite set of training pictures it can be computed, because the perfect network has a formula.

Let $x_t = \sqrt{\bar\alpha_t}\, x + \sqrt{1 - \bar\alpha_t}\, \varepsilon$ be the [noisy picture](vision-forward-diffusion). Given $x_t$ alone, every picture $d_k$ of the training set could be the one behind it, and some fit better than others:

$$w_k = \frac{e^{s_k}}{\sum_j e^{s_j}}, \qquad s_k = -\frac{\lVert x_t - \sqrt{\bar\alpha_t}\, d_k \rVert^2}{2\,(1 - \bar\alpha_t)}$$

The best guess of the clean picture is the mean of all, $\hat{x} = \sum_k w_k d_k$. It belongs to the noise

$$\hat\varepsilon = \frac{x_t - \sqrt{\bar\alpha_t}\, \hat{x}}{\sqrt{1 - \bar\alpha_t}}$$

- `noise_loss(predict, x0, t, alpha_bars, noise)` returns the loss of one batch as a `float`: the mean over all numbers. `x0` and `noise` are $(N, D)$. `t` is a whole number, the same for the batch. `predict(x_t, t)` is the network. It gets the noisy batch and returns its guess of the noise, $(N, D)$.
- `best_predictor(data, alpha_bars)` returns a function `predict(x_t, t)` that gives the best guess of the noise, $(N, D)$, for a training set `data` of the shape $(K, D)$.

### Example

Eight points on a circle play the pictures. The best network of all has a loss of 0 where there is little noise, more than a half in the middle, and nearly 0 again where everything is noise. The last column is a network that always answers 0.

```python
angle = np.arange(8) * np.pi / 4
data = 2 * np.stack([np.cos(angle), np.sin(angle)], axis=1)
bars = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))
rng = np.random.default_rng(0)
x0, noise = data[rng.integers(8, size=20_000)], rng.normal(size=(20_000, 2))
best = best_predictor(data, bars)
for t in (0, 100, 200, 500, 999):
    zero = noise_loss(lambda x, t: 0 * x, x0, t, bars, noise)
    floor = noise_loss(best, x0, t, bars, noise)
    print(f"step {t:3}  best {floor:.3f}  always 0 {zero:.3f}")
```

```text output
step   0  best 0.000  always 0 1.004
step 100  best 0.198  always 0 1.004
step 200  best 0.546  always 0 1.004
step 500  best 0.144  always 0 1.004
step 999  best 0.000  always 0 1.004
```

### Rules

- With little noise, the $s_k$ are in the tens of thousands below 0. The weights must be right all the same, without an overflow, a division by 0 or a warning.
- `predict` is called once for each loss, with the whole noisy batch and `t`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a function that returns a function</summary>

Inside `best_predictor`, define `predict(x_t, t)` and return it. It remembers `data` and `alpha_bars`.

</details>

<details>
<summary>Hint 2: every noisy picture against every clean one</summary>

`x_t[:, None, :] - np.sqrt(bar) * data[None]` has the shape $(N, K, D)$. Its squared length along the last axis gives a table $(N, K)$. Along which axis does the softmax go?

</details>

<details>
<summary>Hint 3: when all scores are far below 0</summary>

If all $e^{s_k}$ are 0 as floats, you divide 0 by 0. The weights do not change if you subtract the largest score of each row first.

</details>

## Theory

### Why the mean is the best guess

A network that is trained with the squared error learns the mean of all right answers, given what it sees. For the noisy point $x_t$ there are eight right answers, one for each point that may be behind it. Point $k$ leads there if the noise was exactly $(x_t - \sqrt{\bar\alpha_t}\, d_k) / \sqrt{1 - \bar\alpha_t}$, and normal noise has this value with a density proportional to $e^{s_k}$. So the weights are the probabilities of the points, given what is seen.

### Three regions

- *Little noise.* It is clear which point it was. The guess is exact, and the loss is 0.
- *Much noise.* The guess $\hat{x}$ is a blur, but it hardly matters. $x_t$ consists of noise nearly completely, so $x_t$ itself is almost the answer.
- *In between* it is decided which point it will become, and nobody can know. This is where the loss has its floor.

## Explanation

The floor explains why the loss curves of diffusion models look so discouraging. After a few thousand steps the loss stands still, at a value that is not 0, and the pictures become better for days. The mean over all $t$ is dominated by a part that no training can lower.

It also shows something disturbing. The perfect network for a finite training set knows its pictures by heart. If one starts from noise and follows it, [the way ends at a training picture](vision-ddpm-sampling-step), exactly. Real networks make new pictures *because* they do not reach the minimum. They cannot store everything, and they smooth between the examples.

Networks do not have to guess the noise. From $x_t$ and one of the two, the other follows. But an error counts differently: at high noise, a small error in the noise is a large one in the picture, by the factor $\sqrt{1 - \bar\alpha_t} / \sqrt{\bar\alpha_t}$, which is 157 at the last step here. So the choice of what to predict is a choice of which steps matter in the loss.

## Afterwards

<details>
<summary>What is a diffusion model asked during training, and what is its loss?</summary>

It sees a picture with noise and says which noise was mixed in. The loss is the mean squared error between its answer and the noise.

</details>

<details>
<summary>Why can this loss not reach 0, even for a perfect network?</summary>

At medium noise, several pictures could be behind what it sees. The best answer is the mean of what fits, and it differs from the noise that was really used.

</details>

<details>
<summary>What would a model with the lowest possible loss on its training set produce?</summary>

The pictures of the training set. New pictures come from the fact that a real network cannot store them all and smooths between them.

</details>
