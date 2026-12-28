---
name: research-cpc-mi-bound
title: A batch of N can prove no more than ln N (CPC)
tags: [self-supervised, information-theory, contrastive-learning]
difficulty: Advanced
---

## Statement

How much does the past of a sound say about its future? *Contrastive predictive coding* (CPC) turns this into a quiz: given a context $c$, find the true continuation $z$ among $N$ candidates. Whoever does well in the quiz must know something, and the loss even says how much: it gives a lower bound for the *mutual information* of $c$ and $z$. But the bound has a ceiling, and you can see it.

`C`, $(N, A)$, holds the contexts, `Z`, $(N, B)$, the continuations, and row $i$ of one belongs to row $i$ of the other. `W` is $(A, B)$. Write three functions:

- `bilinear_scores(C, W, Z)` returns $s_{ij} = c_i^T W z_j$, $(N, N)$: how well continuation $j$ fits context $i$.
- `cpc_loss(scores)` returns the mean loss of the quiz, a `float`. Each context chooses among all $N$ continuations of the batch with a softmax:

$$L = -\frac{1}{N} \sum_i \ln \frac{e^{s_{ii}}}{\sum_j e^{s_{ij}}}$$

- `mi_bound(scores)` returns $\ln N - L$, a `float` in *nats*.

### Example

Each context has five numbers. Each number of the continuation is 0.9 times that of the context, plus noise. For this case the true mutual information is known, and so are the best possible scores: they are bilinear if `C` gets a column of ones and `Z` a column with its squared length.

```python
rng, rho, noise = np.random.default_rng(0), 0.9, 1 - 0.9**2
W = np.diag([rho / noise] * 5 + [-(rho**2) / (2 * noise)])
print("true value:", round(-5 / 2 * np.log(noise), 2))
for N in (2, 8, 64, 512):
    bounds = []
    for _ in range(20):
        c = rng.normal(size=(N, 5))
        z = rho * c + np.sqrt(noise) * rng.normal(size=(N, 5))
        C, Z = np.c_[c, np.ones(N)], np.c_[z, (z**2).sum(axis=1)]
        bounds.append(mi_bound(bilinear_scores(C, W, Z)))
    print(f"N = {N:3}: bound {np.mean(bounds):.2f}, ln N = {np.log(N):.2f}")
```

```text output
true value: 4.15
N =   2: bound 0.66, ln N = 0.69
N =   8: bound 1.93, ln N = 2.08
N =  64: bound 3.30, ln N = 4.16
N = 512: bound 3.90, ln N = 6.24
```

### Rules

- Scores can be in the hundreds without an overflow.
- The contexts choose among continuations, not the other way round.
- A bound can be negative, for scores that are worse than none.

### Hints

<details>
<summary>Hint 1: all scores at once</summary>

A row of `C @ W` is $c_i^T W$. Its products with all continuations are one more matrix product.

</details>

<details>
<summary>Hint 2: without an overflow</summary>

$-\ln \frac{e^{s_{ii}}}{\sum_j e^{s_{ij}}} = \ln \sum_j e^{s_{ij}} - s_{ii}$. `np.logaddexp.reduce` computes the logarithm of the sum safely.

</details>

## Theory

### What the best scores are

The true continuation $z$ comes from $p(z \mid c)$, and the $N - 1$ others from $p(z)$, without regard to $c$. How likely is it that candidate $j$ is the true one? By Bayes' rule, it is proportional to $\frac{p(z_j \mid c)}{p(z_j)}$, since for all candidates the other factors are the same. A softmax gives exactly this if $s_j = \ln \frac{p(z_j \mid c)}{p(z_j)}$. So the best scores do not predict $z$. They say how much *more likely* $z$ becomes through $c$.

### Where the bound comes from

Let $r_j = \frac{p(z_j \mid c)}{p(z_j)}$, with $r_1$ as the true one. With the best scores

$$L = E\left[\ln\left(1 + \frac{1}{r_1} \sum_{j \ge 2} r_j\right)\right] \approx E\left[\ln\left(1 + \frac{N - 1}{r_1}\right)\right] \ge E\left[\ln \frac{N}{r_1}\right] = \ln N - I$$

In the middle, the sum of the others was replaced by its mean: for a continuation drawn from $p(z)$, the mean of $r$ is $\int p(z)\, \frac{p(z \mid c)}{p(z)}\, dz = 1$. The inequality holds on average because $r_1$ is mostly larger than 1. And $E[\ln r_1]$ is the definition of the mutual information $I$. This is a sketch. The bound $I \ge \ln N - L$ has also been proven strictly, on average over batches and for every choice of scores.

A loss cannot be negative, so the bound is never above $\ln N$.

## Explanation

With $N = 2$, the quiz has one question of two answers. Even somebody who is always right has shown only $\ln 2$, one bit. To prove four nats, one must be right among many. In the example the bound comes near the true 4.15 only with hundreds of candidates, although the scores are perfect from the start. For $I$ much larger than $\ln N$, the bound says hardly more than $\ln N$, whatever the truth is.

This is one reason why such methods like large batches or [long queues](research-moco-enqueue). Another is that more candidates contain more that are nearly right, and these teach the most.

One should not take the mutual information too seriously as the goal. A code that keeps everything has the most of it and is of no use. In experiments, tighter bounds did not give better features. What helps seems to be the kind of scores, and the choice of what has to be predicted from what: in CPC, the future from the past, several steps ahead, so that noise does not help and slow structure does.

## Afterwards

<details>
<summary>What is the largest value that the bound can take with 256 candidates?</summary>

$\ln 256 \approx 5.55$ nats, or 8 bits. The loss is never negative.

</details>

<details>
<summary>What do the best scores measure?</summary>

The logarithm of how much more likely the continuation is, given this context, than in general.

</details>

<details>
<summary>What is the bound if the scores say nothing, for example if all are 0?</summary>

The loss is $\ln N$ then, as for blind guessing, and the bound is 0.

</details>
