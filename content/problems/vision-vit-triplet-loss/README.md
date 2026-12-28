---
name: vision-vit-triplet-loss
title: Closer to this one than to that one (triplet loss)
tags: [contrastive-learning, embeddings, metric-learning]
difficulty: Intermediate
---

## Statement

A phone should know its owner's face after seeing it once. No classifier can be trained for every new owner. What works is a network that turns each photo into a point, so that photos of the same person are close and those of others are far. The *triplet loss* teaches this with three photos at a time: an anchor $a$, a positive $p$ of the same person, and a negative $n$ of another one.

With the squared distance $d(x, y) = \lVert x - y \rVert^2$, the loss of $T$ triplets is

$$L = \frac{1}{T} \sum_t \max\big(0,\; d(a_t, p_t) - d(a_t, n_t) + m\big)$$

The negative must be further away than the positive, by at least the margin $m$. Most triplets fulfil this soon and teach nothing, so the choice of triplets is half of the work. Write three functions:

- `triplet_loss(Z, triplets, margin)` returns $L$ as a `float`. `Z` is $(N, D)$, one point for each photo, and `triplets` is $(T, 3)$ with the row numbers $(a, p, n)$.
- `all_triplets(labels)` returns every triplet of a batch, $(T, 3)$. `labels`, $(N,)$, says who is in each photo. $a$ and $p$ are two different photos of one person, in both orders.
- `semi_hard(Z, labels, margin)` returns at most one triplet for each pair $(a, p)$: the one with the closest $n$ that is *further* than $p$, if it is within the margin, $d(a, p) < d(a, n) < d(a, p) + m$. If there is none, the pair is left out.

### Example

Four people with three photos each, as points in the plane.

```python
rng = np.random.default_rng(1)
labels = np.repeat(np.arange(4), 3)
centers = np.array([[0, 0], [2, 0], [0, 2], [2, 2]])
Z = centers[labels] + 0.8 * rng.normal(size=(12, 2))
every, chosen = all_triplets(labels), semi_hard(Z, labels, 1.0)
idle = np.mean([triplet_loss(Z, t[None], 1.0) == 0 for t in every])
print(f"{len(every)} triplets, {idle:.0%} of them without a loss")
print(f"mean loss: all {triplet_loss(Z, every, 1.0):.2f},",
      f"the {len(chosen)} chosen ones {triplet_loss(Z, chosen, 1.0):.2f}")
print("all photos in one point:", triplet_loss(0 * Z, every, 1.0))
```

```text output
216 triplets, 87% of them without a loss
mean loss: all 0.17, the 10 chosen ones 0.54
all photos in one point: 1.0
```

### Rules

- The rows of `all_triplets` and of `semi_hard` can be in any order.
- Without any triplet, both return an array of the shape $(0, 3)$, and `triplet_loss` of it is 0.
- No two distances from the same anchor are equal in the tests of `semi_hard`.
- Triplets hold whole numbers.

### Hints

<details>
<summary>Hint 1: the table of all distances</summary>

`((Z[:, None] - Z) ** 2).sum(axis=2)` is $(N, N)$.

</details>

<details>
<summary>Hint 2: which negatives are allowed</summary>

For one pair, make a row of distances from the anchor, and replace those that are not allowed by $\infty$. Then `argmin` finds the closest of the rest, and an $\infty$ there says that there is none.

</details>

## Theory

### Why not the hardest negative?

The hardest negative is the photo of another person that is closest to the anchor. It has the largest loss, so it should teach the most. At the start of training it does harm. Suppose the network puts all photos into one point. Then every distance is 0, and every triplet has the loss $m$. A little to the side of this point, the gradient of $\lVert x - y \rVert^2$ is $2(x - y)$, which is nearly 0. So the network stays there for a long time.

And if the closest stranger is closer than the positive, the triplet can cost more than $m$. Moving everything towards one point lowers this cost down to $m$. So a training on the hardest negatives alone can walk into the collapse. A *semi-hard* negative is already on the right side of the positive, only not far enough. Its loss is between 0 and $m$, and a collapse would make it worse.

## Explanation

The loss only compares distances with each other. No distance has to have a certain value, and the points of a person need not fall together. That is the difference to a classifier: nothing here depends on how many people there are, and a new one needs no training. To recognize somebody, one compares distances to a stored photo with a threshold.

In a batch of $N$ photos there are on the order of $N^3$ triplets, but only $N^2$ distances. So it is the distances that are computed by the network's work, and the choice comes almost for free. For this, the batch must hold several photos of the same person, which a random batch of a large collection does not.

Newer losses use all negatives of the batch at once. With a [softmax over them](vision-vit-info-nce), the close ones get large weights on their own, and nobody has to choose. In a real network, the points are also scaled to the length 1, so that the distances cannot grow without a limit.

## Afterwards

<details>
<summary>Why do most triplets teach nothing after a short time?</summary>

Their negative is already further than the positive by more than the margin. The loss is 0, and so is its gradient.

</details>

<details>
<summary>What does the loss say if all photos are in one point?</summary>

Exactly the margin, for every triplet. All distances are 0.

</details>

<details>
<summary>What is a semi-hard negative?</summary>

One that is further from the anchor than the positive, but not by the whole margin. It still has a loss, and a collapse would not lower it.

</details>
