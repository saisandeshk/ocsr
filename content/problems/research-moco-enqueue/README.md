---
name: research-moco-enqueue
title: A long memory of negatives, from an encoder that hardly moves (MoCo)
tags: [contrastive-learning, self-supervised, embeddings]
difficulty: Intermediate
---

## Statement

To learn from [two views of the same picture](research-simclr-nt-xent), a network needs many other pictures to compare with, thousands of them. A batch of that size does not fit on one graphics card. MoCo keeps the vectors of earlier batches in a queue and compares with these. But the network changes with every step, so old vectors come from another network than new ones. The remedy is a second network for the queue, which follows the first one very slowly.

Write three functions:

- `momentum_update(slow, fast, m)` takes the weights of both networks, two lists of arrays with the same shapes, and returns the new weights of the slow one: $m \cdot \text{slow} + (1 - m) \cdot \text{fast}$ for each array.
- `enqueue(queue, place, keys)` writes a batch of vectors, `keys`, $(B, D)$, into the queue, $(K, D)$. The first goes to row `place`, the others to the rows after it. Behind the last row, it goes on at row 0. Return the pair of the new queue and the next place.
- `moco_loss(q, k, queue, tau)` returns the loss as a `float`. `q`, $(B, D)$, are the vectors of the fast network for one view of each picture, `k`, $(B, D)$, those of the slow one for the other view. All vectors have length 1. Row $i$ has to find $k_i$ among $k_i$ and the whole queue:

$$L = -\frac{1}{B} \sum_i \ln \frac{e^{q_i \cdot k_i / \tau}}{e^{q_i \cdot k_i / \tau} + \sum_{j=1}^{K} e^{q_i \cdot \text{queue}_j / \tau}}$$

### Example

An "encoder" that is one matrix, and wanders as if it were trained. After 200 steps, how similar are the vectors in the queue to those that the slow encoder would compute for the same pictures now?

```python
for m in (0, 0.9, 0.99, 0.999):
    rng = np.random.default_rng(0)
    pictures = rng.normal(size=(200 * 32, 16))
    fast = [rng.normal(size=(16, 16))]
    slow, queue, place = fast, np.zeros((1024, 16)), 0
    for t in range(200):
        fast = [0.98 * fast[0] + 0.2 * rng.normal(size=(16, 16))]
        slow = momentum_update(slow, fast, m)
        keys = unit(pictures[32 * t : 32 * (t + 1)] @ slow[0])
        queue, place = enqueue(queue, place, keys)
    now = unit(pictures[-1024:] @ slow[0])
    print(m, (np.roll(queue, -place, axis=0) * now).sum(axis=1).mean().round(3))
```

```text output
0 0.7
0.9 0.844
0.99 0.976
0.999 1.0
```

### Rules

- $0 \le m \le 1$. A batch is never larger than the queue, but it need not divide it.
- The vectors of the batch itself are not in the queue when the loss is computed, and the other `k` of the batch are no negatives.
- Scores can be in the hundreds without an overflow.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: around the end of the queue</summary>

The rows are `(place + np.arange(B)) % K`.

</details>

<details>
<summary>Hint 2: the scores of a batch</summary>

One column with the scores of the right answers, `(q * k).sum(axis=1)`, and beside it the table `q @ queue.T`. The right answer is always in column 0.

</details>

<details>
<summary>Hint 3: without an overflow</summary>

$-\ln \frac{e^{s_0}}{\sum_j e^{s_j}} = \ln \sum_j e^{s_j} - s_0$, and `np.logaddexp.reduce(scores, axis=1)` computes the first part safely.

</details>

## Explanation

The queue separates two numbers that belonged together: how many negatives there are, and how many pictures go through the network at a time. With batches of 256, MoCo compares with 65,536 vectors.

The example shows what this rests on. With $m = 0$, the second network is a copy of the first. The oldest vectors in the queue are 32 steps old, and they have drifted away from what the network says today. The loss would then ask which vector is *new*, not which one belongs to the picture. The closer $m$ is to 1, the less the slow network moves while its vectors are in the queue. In the experiments of the paper, $m = 0.999$ worked well, and $m = 0$ not at all.

No gradient goes to the slow network and none into the queue. The vectors there are plain numbers, and nobody remembers how they were computed. This is what saves the memory.

There is a price for a slow follower that learns nothing itself: at any time it is an average of what the fast one was in the past thousand steps. That turned out to be no harm at all. In [BYOL](research-byol-loss), the slow network gives the targets, and there are no negatives any more.

## Afterwards

<details>
<summary>Why is the second network not a copy of the first?</summary>

The queue holds vectors from many earlier steps. If the network that makes them changes quickly, they do not fit together, and comparing them means little.

</details>

<details>
<summary>What is the advantage of a queue over a large batch?</summary>

The number of negatives no longer depends on the memory of the graphics card. The old vectors are stored without what would be needed for their gradients.

</details>

<details>
<summary>Over how many steps does a slow network with m = 0.999 average?</summary>

About $1 / (1 - m) = 1000$. The weight of what the fast network was $t$ steps ago is $(1 - m)\, m^t$.

</details>
