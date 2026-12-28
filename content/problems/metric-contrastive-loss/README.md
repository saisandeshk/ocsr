---
name: metric-contrastive-loss
title: Pull together, push apart, and only up to a margin (contrastive loss)
tags: [metric-learning, loss, gradient]
difficulty: Intermediate
---

## Statement

Two photographs: is it the same person? The number of pixels that differ does not tell. One wants a map that puts photographs of the same person close together, and those of different people far apart. To learn it, one needs only *pairs*, with the answer "same" or "different". With the distance $d$ of a pair on the map, the *contrastive loss* is

$$\ell = \begin{cases} d^2 & \text{same} \\ \max(0,\; m - d)^2 & \text{different} \end{cases}$$

A pair of the same kind is pulled together, always. A different pair is pushed apart until it has the distance $m$, the *margin*. Beyond it, the pair is left in peace.

`Z` holds the places on the map, $(N, K)$. `pairs` is $(P, 2)$ with row numbers, and `same` is a boolean array, $(P,)$.

- `contrastive_loss(Z, pairs, same, margin=1.0)` returns the mean of $\ell$ over all pairs, as a `float`.
- `contrastive_gradient(Z, pairs, same, margin=1.0)` returns the slope of this mean for each place, $(N, K)$.

### Example

Forty rows with ten columns, of which only the first says something about the class. The map is a matrix $A$, $(10, 2)$, with $Z = XA$. It is trained twice: once with all pairs, and once only with those that are the same. Which columns does it use in the end?

```python
rng = np.random.default_rng(0)
group = np.repeat([0, 1], 20)
X = rng.normal(size=(40, 10))
X[:, 0] += 4 * group
pairs = np.array(np.triu_indices(40, k=1)).T
same = group[pairs[:, 0]] == group[pairs[:, 1]]
for name, use in (("all pairs", same | True), ("only the same", same)):
    A = 0.1 * np.random.default_rng(1).normal(size=(10, 2))
    for _ in range(2000):
        A -= 0.05 * X.T @ contrastive_gradient(X @ A, pairs[use], same[use])
    loss = contrastive_loss(X @ A, pairs[use], same[use])
    print(name, round(loss, 3), np.linalg.norm(A, axis=1).round(2))
```

```text output
all pairs 0.051 [0.23 0.01 0.04 0.09 0.02 0.02 0.01 0.06 0.03 0.01]
only the same 0.0 [0. 0. 0. 0. 0. 0. 0. 0. 0. 0.]
```

The second loss is perfect, and the map is worthless: it puts everything in one place.

### Rules

- A row can appear in many pairs, and its slopes add up.
- For a different pair at the distance 0, no direction leads apart. Its slope is 0, without a warning from NumPy.
- No loop over the pairs. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the slope for one pair</summary>

Let $a = z_i - z_j$, so $d = \lVert a \rVert$. The slope of $d^2$ for $z_i$ is $2a$. For the other case, the slope of $d$ itself is $a / d$. What comes out for $(m - d)^2$? And what is the slope for $z_j$?

</details>

<details>
<summary>Hint 2: adding up over the pairs</summary>

`G[pairs[:, 0]] += ...` counts a row only once, even if it stands in several pairs. `np.add.at(G, pairs[:, 0], ...)` adds each time.

</details>

## Theory

### Why the pushing is needed

Look at the pulls alone. The loss is smallest if all distances are 0, and the shortest way there is a map that sends everything to the same point. It never makes a mistake with "same". This is called a *collapse*, and every method that learns from similar pairs needs something against it.

### Why there is a margin

Without one, different pairs would be pushed without end. The easiest way to a smaller loss would be to move pairs that are already far apart even farther, and the map would spend all its strength on those that need no help. With the margin, it cares only about different pairs that are still too close. It is the same idea as in the [street](problem-55-linear-svm-hinge-loss) of a support vector machine.

The size of the margin is arbitrary in one sense: twice the margin gives the same map, twice as large.

## Explanation

After training with all pairs, the first column has a large weight and the noise columns have small ones. The distance on the map is $\lVert (x - x') A \rVert$, so $A A^\top$ takes the place that the inverse covariance has in the [Mahalanobis distance](problem-97-gaussian-log-likelihood). Learning a map like this is therefore called *metric learning*.

Most different pairs are soon beyond the margin and teach nothing any more. In practice, one searches for the ones that are still too close, which are called *hard negatives*. If one picks pairs at random, the training comes to a halt with a loss near 0 and a mediocre map.

The loss dates from 2005, for signatures and faces. Its successors compare more than two at a time. The triplet loss asks that a stranger be farther away than a friend, by a margin. Methods such as SimCLR and CLIP take all others in the batch as strangers at once, and replace the margin by a [softmax](research-clip-logits).

PyTorch has a relative of it as `CosineEmbeddingLoss`.

## Afterwards

<details>
<summary>What does the contrastive loss do with a pair of different things?</summary>

It pushes them apart as long as they are closer than the margin, and leaves them alone beyond it.

</details>

<details>
<summary>What happens if one trains only with pairs that belong together?</summary>

The map collapses: everything lands on the same point, and the loss is 0.

</details>

<details>
<summary>Why does one look for hard negatives?</summary>

Most different pairs are soon beyond the margin and have the slope 0. Only those that are still too close teach something.

</details>
