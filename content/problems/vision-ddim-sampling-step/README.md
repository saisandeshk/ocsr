---
name: vision-ddim-sampling-step
title: Five steps in place of a thousand (DDIM sampling)
tags: [diffusion, generative-models, sampling]
difficulty: Advanced
---

## Statement

[Sampling with DDPM](vision-ddpm-sampling-step) asks the network a thousand times for one picture. DDIM uses the same network, without any further training, and gets by with ten or fifty calls. The idea: use the guess of the noise to compute what the *clean* picture would look like, and then go back along the same line, not to the next noise level but to one far below.

$$\hat{x} = \frac{x_t - \sqrt{1 - \bar\alpha_t}\; \hat\varepsilon}{\sqrt{\bar\alpha_t}}, \qquad x_{t'} = \sqrt{\bar\alpha_{t'}}\; \hat{x} + \sqrt{1 - \bar\alpha_{t'}}\; \hat\varepsilon$$

Here $t'$ can be any level, and $t' = -1$ stands for the clean picture, with $\bar\alpha_{-1} = 1$. No fresh noise comes in. The same noise at the start always leads to the same picture.

- `ddim_step(x_t, eps_pred, t, t_prev, alpha_bars)` goes from level `t` to level `t_prev`.
- `ddim_sample(predict, x, steps, alpha_bars)` starts from the noise `x` at level $T - 1$ and calls `predict(x, t)` exactly `steps` times. The levels lie at equal distances: `np.linspace(T - 1, 0, steps)`, rounded with `np.rint`. After the last of them it goes to $-1$. Return the clean pictures, in the shape of `x`.

The starter brings `best_predictor(data, alpha_bars)` along, the [perfect network](vision-noise-prediction-loss) for a small set of pictures.

### Example

Eight points on a circle with radius 2 play the pictures. How far do 500 walks end from the nearest one?

```python
angle = np.arange(8) * np.pi / 4
data = 2 * np.stack([np.cos(angle), np.sin(angle)], axis=1)
bars = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))
predict = best_predictor(data, bars)
noise = np.random.default_rng(0).normal(size=(500, 2))
for steps in (1, 2, 5, 50):
    x = ddim_sample(predict, noise, steps, bars)
    distance = np.linalg.norm(x[:, None] - data, axis=2).min(axis=1)
    print(steps, distance.mean().round(4))
```

```text output
1 1.9849
2 0.0075
5 0.0
50 0.0
```

With one step, all of them end in the middle of the circle: the mean of all pictures is the best guess from pure noise. With five, they are there.

### Rules

- `steps` is at least 1 and at most $T$. With one step, the only level is $T - 1$.
- `predict` gets `t` as a whole number.
- `ddim_step` works in both directions: `t_prev` may also be larger than `t`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the level -1</summary>

In Python, `alpha_bars[-1]` is not an error. It is the last entry, and that is the opposite of what you need. So this level has to be asked for.

</details>

<details>
<summary>Hint 2: pairs of levels</summary>

Each step needs the level where it stands and the one where it goes. With a list `levels`, the second ones are `levels[1:]` with one more at the end.

</details>

## Theory

### A walk without dice

In DDPM, each step takes a little noise away and adds a little fresh noise. DDIM keeps the noise that is there, and only changes the mixture: less $\hat\varepsilon$, more $\hat{x}$. If the guess were exactly right, one jump to the end would be enough. It is not, because from strong noise the guess is only the mean of what is possible. So one goes a part of the way, asks again, and gets a better answer.

Make the steps smaller and smaller, and the walk becomes a smooth curve, the solution of a differential equation. The guess of the network is its slope. `ddim_step` is one step of the simplest method for such equations, and better methods reach the same place with 10 or 20 calls.

### What a fixed route is good for

- The noise at the start is a kind of address. Two addresses that lie close lead to similar pictures, and halfway between them lies a picture in between.
- One can walk the other way, from a picture to the noise that would produce it. Change the text that goes with it, walk back, and the picture is edited.

## Explanation

The trap is $\bar\alpha_{-1}$. As an index, $-1$ gives the last level, which is pure noise, and the result is a picture that was finished and then drowned again. There is no error message.

The levels need not lie at equal distances. The rounding is a detail that programs treat differently, and with few steps it can be seen in the pictures. Many tables that compare methods really compare the choice of the levels.

Why does this example need only five steps? With eight points, it is decided early where a walk will end, and from there on the guess does not change. Real pictures have details that are decided late, and 20 to 50 steps are usual.

Between DDIM and DDPM there are mixtures. A number $\eta$ says how much fresh noise is added: 0 is this method, and 1 is close to DDPM.

## Afterwards

<details>
<summary>What does DDIM compute in each step before it goes on?</summary>

The clean picture that belongs to the guess of the noise. Then it mixes this picture with the same noise again, at the lower level.

</details>

<details>
<summary>What comes out if you go from pure noise to the clean picture in a single step?</summary>

The mean of all pictures of the training set, a gray blur. It is the best guess that is possible from pure noise.

</details>

<details>
<summary>What does it mean for the use that DDIM adds no noise?</summary>

The same start gives the same picture each time. One can move between two pictures, and walk back from a picture to its noise.

</details>
