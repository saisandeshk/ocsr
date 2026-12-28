---
name: vision-classifier-free-guidance
title: More like the text, and less varied (classifier-free guidance)
tags: [diffusion, generative-models, sampling]
difficulty: Advanced
---

## Statement

A diffusion model is told what to draw: "a red bicycle". It listens, but not very well, and the picture shows a street with something red in it. *Classifier-free guidance* makes it listen. The network is asked twice in each step, once with the text and once without. The difference of the answers is what the text has changed. Then one goes further in this direction than the network itself would:

$$\hat\varepsilon = \hat\varepsilon_\text{without} + w\,(\hat\varepsilon_\text{with} - \hat\varepsilon_\text{without})$$

For this, the network must be able to answer without a text. So in training, some of the texts are replaced by an empty one.

- `drop_condition(cond_ids, p, null_id, rng)` returns a copy of `cond_ids`, $(N,)$ whole numbers, in which each entry is replaced by `null_id` with the probability `p`. Draw `rng.random(N)` once, and replace where the number is below `p`.
- `guided(model, cond_ids, null_id, w)` returns a function `predict(x, t)` that gives the guided guess of the noise for `x`, $(N, D)$. The network is called as `model(x, t, ids)`. Call it *once* for each `predict`, with a batch of $2N$ rows: first `x` with `cond_ids`, then `x` again with `null_id` in every row.

The starter brings `ddim_sample(predict, x, steps, alpha_bars)` along, which [makes pictures](vision-ddim-sampling-step) with such a function. `two_classes(alpha_bars)` is a finished network: class 0 has pictures around $-1$, class 1 around $+1$, both with a spread of 0.5, and with class 2 it does not know which of the two it is.

### Example

5,000 pictures of class 1. Without guidance, $w = 1$, their mean and spread are right. With more, they move *beyond* the mean of the class, and become more and more alike.

```python
bars = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))
model = two_classes(bars)
noise = np.random.default_rng(0).normal(size=(5000, 1))
for w in (0, 1, 2, 4, 8):
    predict = guided(model, np.ones(5000, int), null_id=2, w=w)
    x = ddim_sample(predict, noise, 100, bars)
    print(w, x.mean().round(2), x.std().round(2))
```

```text output
0 -0.01 1.1
1 0.99 0.48
2 1.32 0.35
4 1.67 0.28
8 2.11 0.24
```

### Rules

- With $w = 0$ the text plays no part, and with $w = 1$ the answer is that of the network with the text.
- `t` is passed on to the network as it comes.
- Nothing that is passed in gets changed, `cond_ids` neither.

### Hints

<details>
<summary>Hint 1: one call for two questions</summary>

`np.concatenate([x, x])` puts the batch twice under itself. Which ids belong to the second half? And how do you get two arrays out of the one answer?

</details>

<details>
<summary>Hint 2: check the formula at two points</summary>

Put $w = 0$ and $w = 1$ into it. If the results are the wrong way round, the two halves are.

</details>

## Theory

### What is being amplified

The guess of the noise is, up to a factor, the direction in which pictures become more probable. The network with the text follows the logarithm of $p(x \mid \text{text})$, and the one without follows $\ln p(x)$. By Bayes' rule, their difference belongs to $\ln p(\text{text} \mid x)$: how clearly does the picture show what the text says? With $w > 1$, this counts $w$ times.

So the walk looks for pictures that a judge would assign to the text without any doubt. A typical picture of class 1 lies at $+1$. But at $+1.7$, the doubt is smaller, because class 0 is farther away.

### Where the variety goes

Pictures at the border between the classes are rare in the result, even though they exist in the data. The spread falls from 0.5 to 0.24. For real models this looks like strong colors, objects in the middle, and faces that resemble each other.

## Explanation

Guidance is a trade, not an improvement for free: the pictures fit the text better and are less varied. Values between 3 and 8 are common for pictures from text. If the result looks burnt, with colors at their limit, $w$ is too large.

The doubled batch is what programs really do. One call with $2N$ rows is faster than two calls with $N$. Still, each picture costs twice as much, and this is why some models are trained afterwards to give the guided answer in a single pass.

The empty text need not be empty. If one writes there what should *not* be in the picture, the walk goes away from it. This is the "negative prompt".

Some papers write $(1 + w)\,\hat\varepsilon_\text{with} - w\,\hat\varepsilon_\text{without}$. Their $w$ is smaller by 1. The usual share of dropped texts in training is 10 to 20%.

## Afterwards

<details>
<summary>What does classifier-free guidance compute in each step?</summary>

The guess of the noise with the text and without it. Then it goes from the second in the direction of the first, w times as far as the difference.

</details>

<details>
<summary>What do you gain with a large w, and what do you lose?</summary>

The pictures show more clearly what the text says. They become more alike and lie beyond what is typical for the data.

</details>

<details>
<summary>What has to happen in training so that guidance is possible?</summary>

A part of the texts is replaced by an empty one, so the same network also learns to answer without a text.

</details>
