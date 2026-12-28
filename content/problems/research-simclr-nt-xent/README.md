---
name: research-simclr-nt-xent
title: Two views of one picture
tags: [contrastive-learning, self-supervised, embeddings]
difficulty: Advanced
---

## Statement

Take a picture without any label. Cut out a piece, turn its colors, and do the same a second time in another way. You have two *views* that look different and show the same thing. A network that gives similar vectors to both, and different ones to all other pictures, has learned what matters in a picture, and nobody has told it a single word.

This is the method SimCLR. A batch holds $2N$ views, `Z`, $(2N, D)$, where the rows $2k$ and $2k + 1$ show the same picture. With $s_{ij}$ as the cosine of rows $i$ and $j$, divided by a temperature $\tau$, and $i'$ as the partner of $i$, the loss is

$$L = -\frac{1}{2N} \sum_{i} \log \frac{e^{s_{i i'}}}{\sum_{j \ne i} e^{s_{ij}}}$$

Every row looks for its partner among all $2N - 1$ *others*. It must not find itself.

Write two functions.

`nt_xent(Z, temperature=0.5)` returns $L$ as a `float`.

`found(Z)` returns the share of rows whose most similar other row is their partner, as a `float`. It tells more about how good the vectors are than the loss.

### Example

Two pictures with two views each, and every view finds its partner. Then four views that are all the same: the network has collapsed. The loss is $\ln 3$, as for blind guessing among three. In the last line, the rows are in the wrong order, and nobody finds the partner.

```python
Z = np.array([[1.0, 0.1], [1.0, -0.1], [0.0, 1.0], [0.2, 1.0]])
print(round(nt_xent(Z), 4), found(Z))
print(round(nt_xent(np.ones((4, 2))), 4), round(np.log(3), 4))
print(found(Z[[0, 2, 1, 3]]))
```

```text output
0.3029 1.0
1.0986 1.0986
0.0
```

### Rules

- No row is all zeros. $N$ is at least 1. With a single picture, the loss is 0.
- Small temperatures such as 0.001 must not overflow, and there is no warning.
- For `found`, no two similarities of a row are equal in the tests.
- `Z` is not changed.

### Hints

<details>
<summary>Hint 1: who is my partner?</summary>

0 and 1 belong together, 2 and 3, 4 and 5. Which operation on a whole number exchanges the two of a pair?

</details>

<details>
<summary>Hint 2: not myself</summary>

The cosine with oneself is 1, the largest there is. Which score has to stand there so that its exponential is 0?

</details>

## Theory

### What pulls and what pushes

For one row, the loss is

$$-s_{i i'} + \log \sum_{j \ne i} e^{s_{ij}}$$

The first part wants the two views close together. If it were alone, the network would give the same vector to every picture, and be done. The second part is close to the largest score among all others. It wants the other pictures far away. Both together spread the pictures over the sphere, and keep the views of each one together.

### What is left at best

Let the partner have the cosine 1 and all others $-1$, which is more than can be reached. Even then the loss is $\log\big(1 + (2N - 2)\, e^{-2/\tau}\big)$, and not 0. For $\tau = 0.5$ and $N = 1000$, that is 3.6. So the plain value of the loss says little, and one cannot compare it between batch sizes or temperatures. The share that `found` returns can be compared.

## Explanation

Forgetting to take out the diagonal gives a loss that still falls during training. But the row itself, with the cosine 1, sits in the sum as a competitor that can never be pushed away. The result is a loss that is too large, and gradients that are too small.

What the network learns is decided by *how* the views are made. If only the position of the cut changes, it is enough to compare the colors, and the network learns nothing else. That is why SimCLR also distorts the colors strongly. What should not matter has to be changed at random.

Compared with [pictures and captions](vision-vit-info-nce), there is one table here instead of two, and every row plays both parts. So there are $2N - 2$ wrong candidates for each row.

Later methods such as BYOL do without the pushing. They avoid the collapse in another way: the two views go through two networks, and one of them follows the other slowly.

## Afterwards

<details>
<summary>What makes a positive pair in SimCLR, and what the negatives?</summary>

Two random views of the same picture are the pair. All views of the other pictures in the batch are the negatives.

</details>

<details>
<summary>Why must the similarity of a row with itself be left out?</summary>

It is always 1, the largest possible. The row would choose itself, and could never be pushed away.

</details>

<details>
<summary>What keeps the network from giving the same vector to all pictures?</summary>

The negatives: the sum below the line pushes different pictures apart.

</details>
