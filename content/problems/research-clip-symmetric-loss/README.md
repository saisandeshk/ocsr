---
name: research-clip-symmetric-loss
title: Every pair by itself
tags: [multimodal, contrastive-learning, memory]
difficulty: Advanced
---

## Statement

$N$ pictures and their $N$ captions give a table of scores $s$, $(N, N)$, with the right pairs on the diagonal. There are two ways to learn from it.

*CLIP* treats it as a choice. Each picture [chooses among all captions](vision-vit-info-nce), and each caption among all pictures:

$$L_{\text{CLIP}} = \frac12\left[\, -\frac1N \sum_i \ln \frac{e^{s_{ii}}}{\sum_j e^{s_{ij}}} \;-\; \frac1N \sum_i \ln \frac{e^{s_{ii}}}{\sum_j e^{s_{ji}}} \,\right]$$

*SigLIP* asks a separate question for each of the $N^2$ pairs: do these two belong together, yes or no? With $y_{ij} = 1$ on the diagonal and $-1$ everywhere else, and a bias $b$,

$$L_{\text{SigLIP}} = -\frac1N \sum_{i, j} \ln \sigma\big(y_{ij}\,(s_{ij} + b)\big)$$

For a choice, one needs a whole row and a whole column of the table at once. For separate questions, any piece of the table will do. With 32,000 pairs, the table has a billion entries, so this matters.

- `clip_loss(scores)` returns $L_{\text{CLIP}}$ as a `float`.
- `siglip_loss(scores, bias)` returns $L_{\text{SigLIP}}$ as a `float`.
- `siglip_in_pieces(images, texts, scale, bias, size)` returns the same loss without ever making the whole table. `images` and `texts` are $(N, D)$ with vectors of length 1, and $s_{ij}$ is `scale` times their dot product. No array may have more than `size` times `size` scores.

### Example

Three pairs. In the second table, the first picture likes its own caption and the second caption equally well. For the table in pieces, the loss is the same.

```python
clear = np.array([[9.0, 0, 0], [0, 9, 0], [0, 0, 9]])
mixed = clear + np.array([[0, 9.0, 0], [0, 0, 0], [0, 0, 0]])
for scores in (clear, mixed):
    print(round(clip_loss(scores), 3), round(siglip_loss(scores, bias=-5.0), 3))

rng = np.random.default_rng(0)
a, b = rng.normal(size=(2, 1000, 16))
a, b = (x / np.linalg.norm(x, axis=1, keepdims=True) for x in (a, b))
print(round(siglip_in_pieces(a, b, 10.0, -10.0, size=128), 6))
print(round(siglip_loss(10.0 * a @ b.T, -10.0), 6))
```

```text output
0.0 0.032
0.231 1.369
10.748744
10.748744
```

### Rules

- Scores can be in the thousands without an overflow, and no `inf` comes out.
- $N$ need not be a multiple of `size`.
- The two ways to compute the SigLIP loss may differ by rounding only.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the logarithm of a sigmoid</summary>

$-\ln \sigma(x) = \ln(1 + e^{-x})$. `np.logaddexp(0, -x)` computes it without an overflow. What does `np.logaddexp.reduce` do along an axis?

</details>

<details>
<summary>Hint 2: where a piece meets the diagonal</summary>

A piece consists of some rows and some columns of the table. It contains right pairs only where the number of the row and that of the column are the same. Compare the two ranges of numbers, `rows[:, None] == columns`.

</details>

## Theory

### Why the bias is there

Of the $N^2$ questions, only $N$ have the answer yes. At the start, all scores are around 0, and without a bias every wrong pair would cost $\ln 2$: together a loss of nearly $N \ln 2$, which would push everything apart in the first steps. A bias of $-10$ says from the start that a pair chosen at random does not belong together. It is learned like the scale.

### What pieces are good for

In a large training, each graphics card has a part of the pictures and a part of the captions. For CLIP, every card needs the vectors of all others, and then whole rows and columns of the table. For SigLIP, the cards can pass their captions around in a circle: each computes one piece of the table at a time, adds up its loss and forgets it. No sum over a row connects the pieces.

## Explanation

The two losses want different things. For CLIP, only differences within a row or a column count: if all scores rise by 5, nothing changes. SigLIP has a fixed point at which "yes" begins, $s = -b$. So its scores can be read as probabilities for a single pair, which one can use to find out whether *any* of the captions fits.

If two pictures in the batch have the same caption, both losses are unfair to them. CLIP makes the two compete for one share. SigLIP says "no" to a pair that belongs together. In both cases, it is one mistake among many right answers.

SigLIP reaches the quality of CLIP with smaller batches, and it goes on working where the table for a softmax would no longer fit anywhere.

## Afterwards

<details>
<summary>Why can the loss of SigLIP be computed piece by piece, and that of CLIP cannot?</summary>

Each pair has its own yes or no question, so the loss is a plain sum over all pairs. In CLIP, a softmax over a whole row or column connects them.

</details>

<details>
<summary>What is the bias in SigLIP good for?</summary>

Nearly all pairs do not belong together. With a negative bias, the model says so from the start, and the first steps are not spent on learning that.

</details>
