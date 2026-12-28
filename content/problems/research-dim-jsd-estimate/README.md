---
name: research-dim-jsd-estimate
title: Does this piece belong to that picture? (Deep InfoMax)
tags: [self-supervised, information-theory, embeddings]
difficulty: Intermediate
---

## Statement

A network reads a picture and writes a summary of it. What should the summary contain, if there are no labels? *Deep InfoMax* answers with a game. A judge sees a summary and a small piece, and has to say whether they come from the same picture. If the judge can do that for *every* piece, the summary holds what is true of the whole picture.

The judge gives a score $T$, positive for "same picture". With the *softplus* function $\text{sp}(x) = \ln(1 + e^x)$, the quality of a judge is

$$J = \text{mean}\big[-\text{sp}(-T)\big]_\text{same} - \text{mean}\big[\text{sp}(T)\big]_\text{other}$$

It is 0 for a judge who is always right and certain, and $-2 \ln 2 \approx -1.386$ for one who always says 0. Write three functions:

- `softplus(x)` works on arrays of any shape, for every number.
- `jsd_estimate(same, other)` returns $J$ as a `float` for two arrays of scores of any shape and size.
- `infomax(pieces, summaries, W)` returns $J$ for a batch. `pieces`, $(N, M, D)$, has $M$ pieces of each of $N$ pictures, `summaries` is $(N, G)$, and `W` is $(D, G)$. The score of a piece $x$ and a summary $g$ is $x^T W g$. Each summary meets all pieces: the $M$ of its own picture are "same", those of all others are "other".

### Example

Each of 64 pictures has four pieces. The first eight features of a piece are shared by all pieces of a picture, the other eight are its own. Two summaries with eight features each: one keeps what is shared, one keeps what is special about the first piece. The judge may choose how sure to be, by the size of `W`.

```python
rng = np.random.default_rng(0)
shared = np.repeat(rng.choice([-1.0, 1.0], size=(64, 1, 8)), 4, axis=1)
own = rng.choice([-1.0, 1.0], size=(64, 4, 8))
pieces = np.concatenate([shared, own], axis=2)
W = np.concatenate([np.eye(8), np.eye(8)])
for name, g in [("nothing", np.zeros((64, 8))), ("the first piece", own[:, 0]),
                ("what is shared", shared[:, 0])]:
    best = max(infomax(pieces, g, size * W) for size in (0.1, 0.2, 0.4, 0.8))
    print(f"knows {name:15} {best:.2f}")
```

```text output
knows nothing         -1.39
knows the first piece -1.34
knows what is shared  -0.98
```

### Rules

- Scores can be in the thousands, positive or negative, without an overflow.
- The two means are taken on their own. It does not matter that there are more pairs of the second kind.
- $N$ is at least 2.

### Hints

<details>
<summary>Hint 1: a softplus that does not overflow</summary>

$\ln(1 + e^x) = \ln(e^0 + e^x)$, and `np.logaddexp(0, x)` computes this safely.

</details>

<details>
<summary>Hint 2: every summary with every piece</summary>

`pieces @ W` is $(N, M, G)$. Multiplied with the summaries, turned around, it becomes $(N, M, N)$: the picture of the piece, the piece, and the picture of the summary.

</details>

## Theory

### What J measures

Let $p$ be the distribution of true pairs and $q$ that of pairs put together at random. The judge who does best says $T = \ln \frac{p}{q}$, as in a [GAN](research-gan-optimal-discriminator). Then $-\text{sp}(-T) = \ln \frac{p}{p + q}$ and $-\text{sp}(T) = \ln \frac{q}{p + q}$, and

$$J = E_p\left[\ln \frac{p}{p + q}\right] + E_q\left[\ln \frac{q}{p + q}\right] = 2\, \text{JSD}(p, q) - 2 \ln 2$$

JSD is the *Jensen-Shannon divergence*. It is 0 if both are the same, which means that summary and piece have nothing to do with each other. It is $\ln 2$ if true pairs never happen by chance. The mutual information is another measure for the difference between the same $p$ and $q$. When one grows, the other mostly does too, but $J$ is not the mutual information itself.

## Explanation

Both summaries in the example hold eight bits about their picture. If only the information counted, they would be equally good. The game prefers the shared part, because it is needed for all four pieces. What only one piece knows helps for this piece and leaves the judge guessing for the three others. So texture and noise in a corner are left out, and what holds everywhere is kept: the kind of object, the light, the style.

Compare this with [CPC](research-cpc-mi-bound). There, the right piece must be found among $N$, and the result can prove no more than $\ln N$. Here every pair is a yes-or-no question of its own, and so $J$ needs no large batch. In turn, its value is not a number of bits.

The pieces are not cut out of the picture. A convolutional network gives a grid of features, and each place in it has seen only a part of the picture. So one pass gives all pieces, and a few more layers turn them into the summary. Judge and network are trained together, and both want the same: a high $J$. This is the difference to a GAN, where they work against each other.

## Afterwards

<details>
<summary>Why does the summary leave out what only one piece knows?</summary>

It must help the judge with every piece of the picture. A detail of one place helps for one piece only, and takes room that is needed for what all share.

</details>

<details>
<summary>Which value does J have if the summary says nothing about the picture?</summary>

$-2 \ln 2 \approx -1.386$. The best judge then always says 0, which is "one half".

</details>

<details>
<summary>What is the difference between this judge and that of a GAN?</summary>

The formula is the same. But here the network that makes the features helps the judge, and in a GAN it tries to deceive it.

</details>
