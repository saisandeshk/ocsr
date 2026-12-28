---
name: vision-forward-diffusion
title: A thousand small steps are one large one (forward diffusion)
tags: [diffusion, generative-models, probability]
difficulty: Intermediate
---

## Statement

To train a diffusion model, one needs pictures with a little noise, with much, and with nothing but noise. They are made step by step. Each step makes the picture a little weaker and adds a little noise:

$$x_t = \sqrt{1 - \beta_t}\; x_{t-1} + \sqrt{\beta_t}\; \varepsilon_t, \qquad t = 0, \dots, T - 1$$

where $x_{-1}$ is the clean picture and each $\varepsilon_t$ is fresh noise, with mean 0 and variance 1. For step 700, that would be 701 steps for every picture of every batch. Fortunately, one jump leads to the same place, with $\bar\alpha_t = (1 - \beta_0) \cdots (1 - \beta_t)$ from the [schedule](vision-noise-schedules):

$$x_t = \sqrt{\bar\alpha_t}\; x_{-1} + \sqrt{1 - \bar\alpha_t}\; \varepsilon$$

Write both, and see that it is true.

- `step_by_step(x0, betas, noises)` takes the clean picture `x0`, of any shape, `betas`, $(T,)$, and one array of noise for each step, $(T, \dots)$ with the shape of `x0` behind. It returns the picture after the last step.
- `q_sample(x0, t, alpha_bars, noise)` jumps, for a whole batch. `x0` and `noise` have the shape $(N, \dots)$, such as $(N, C, H, W)$. `t` is $(N,)$: each picture has a step of its own. The result has the shape of `x0`.

### Example

A picture of 6 by 6 pixels after 1, 101 and 301 steps. Then 100,000 pixels with the value 1, after 300 single steps and after one jump: the mean and the spread agree.

```python
betas = np.linspace(0.0001, 0.02, 1000)
bars = np.cumprod(1 - betas)
rng = np.random.default_rng(3)
drawn = ["  ##  ", " #### ", "######", " #### ", " #  # ", " #  # "]
house = np.array([[1.0 if c == "#" else -1.0 for c in row] for row in drawn])
t = np.array([0, 100, 300])
noisy = q_sample(np.stack([house] * 3), t, bars, rng.normal(size=(3, 6, 6)))
gray = lambda v: " .+#"[np.searchsorted([-0.7, 0.0, 0.7], v)]
for rows in zip(*noisy):
    print("   ".join("".join(gray(v) for v in row) for row in rows))
ones = np.ones((1, 100_000))
slow = step_by_step(ones[0], betas[:300], rng.normal(size=(300, 100_000)))
fast = q_sample(ones, np.array([299]), bars, rng.normal(size=ones.shape))
for pixels in (slow, fast):
    print(pixels.mean().round(2), pixels.std().round(2))
```

```text output
  ##      .++     + #.+.
 ####     +###      ###+
######   ###+##   #+++#.
 ####     +#+#     +##. 
 #  #     #  +    .#..+.
 #  #     #  #     # .+.
0.63 0.78
0.63 0.78
```

### Rules

- `t` counts from 0. After step 0, the picture has one portion of noise already.
- `q_sample` works without a loop over the batch, for any number of axes behind the first.
- With an empty `betas`, `step_by_step` returns the picture as it is.
- The noise comes from outside, and the functions draw none. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: a number for each picture</summary>

`alpha_bars[t]` gives $N$ numbers, one for each picture. `x0` may have the shape $(N, C, H, W)$. Which shape must the $N$ numbers have, so that each is multiplied with a whole picture? And how do you write this for any number of axes?

</details>

<details>
<summary>Hint 2: when nothing complains</summary>

Three pictures of 6 by 3 pixels: numbers of the shape `(3,)` would fit there without an error, and be multiplied with the columns.

</details>

## Theory

### Why one jump is enough

Take two steps and put the first into the second. With $a_t = 1 - \beta_t$:

$$x_1 = \sqrt{a_1 a_0}\; x_{-1} + \sqrt{a_1 (1 - a_0)}\; \varepsilon_0 + \sqrt{1 - a_1}\; \varepsilon_1$$

The last two terms are independent noise. The sum of two normal variables is normal again, and the variances add up: $a_1 (1 - a_0) + (1 - a_1) = 1 - a_1 a_0$. So both together are *one* portion of noise with the variance $1 - \bar\alpha_1$. The next step repeats the argument.

This needs noise from the normal distribution. For other noise, the variance would agree and the shape would not, at least not after few steps.

### Why the steps are there at all

If one jump is enough for the way into the noise, why not take one jump back? Because the way back has no formula. From a picture full of noise, many clean pictures are possible, and the best single guess is their mean, a blur. A *small* step back is different: there the answer is nearly certain, and it can be learned.

## Explanation

The jump is what makes diffusion models cheap to train. For each picture, draw a random step, jump there, and ask the network about this step alone. No picture has to walk the whole way.

The classic mistake is `alpha_bars[t]` without new axes. With a batch of $N$ pictures of the shape $(N, C, H, W)$, NumPy and PyTorch line up the *last* axes. If the width happens to be $N$, there is no error, and each column of pixels gets the noise level of another picture. In PyTorch code you see `alpha_bars[t].view(-1, 1, 1, 1)` or a helper called `extract`.

The pictures should have a mean of about 0 and a variance of about 1, so pixels are moved from 0 to 255 into the range from -1 to 1 first. Only then does the sum of both variances stay near 1, and the network sees numbers of the same size at every step.

## Afterwards

<details>
<summary>Why can one jump to any noise level, without going through the steps?</summary>

Each step scales the picture and adds normal noise. Independent normal noise adds up to normal noise again, and the variances add. So all steps together are one scaling and one portion of noise.

</details>

<details>
<summary>Each picture of a batch has a step of its own. What has to be done with the N factors before multiplying?</summary>

They get as many axes of length 1 as a picture has, such as (N, 1, 1, 1). Otherwise they are lined up with the last axis, the columns of pixels.

</details>

<details>
<summary>If the way into the noise is one jump, why does the way back take many steps?</summary>

From strong noise, many pictures are possible, and one guess gives their mean, a blur. For a small step back, the answer is nearly certain.

</details>
