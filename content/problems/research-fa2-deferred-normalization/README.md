---
name: research-fa2-deferred-normalization
title: Attention piece by piece, divided once
tags: [attention, gpu, papers]
difficulty: Advanced
---

## Statement

The softmax of attention seems to need all scores of a query at once: the largest one, and the sum. A fast kernel sees only a tile of keys at a time and forgets the scores before the next tile comes. It gets by with a *state*, which has three things for each of its $B$ queries:

| | | |
| --- | --- | --- |
| $m$ | $(B,)$ | the largest score so far |
| $\ell$ | $(B,)$ | the sum of $e^{s - m}$ over all scores $s$ so far |
| $o$ | $(B, d_v)$ | the sum of $e^{s - m} \cdot v$, with the value $v$ that belongs to each score |

Everything is measured from the largest score so far. If a tile brings a larger one, $m'$, the old sums have to be brought to the new measure first, with the factor $e^{m - m'}$. The division by $\ell$, which makes real weights out of it, has to happen only once, after the last tile. This is one of the changes that made FlashAttention-2 faster than the first version, which divided after every tile.

Write two functions.

- `absorb(state, Q, K, V)` returns the state after another tile. `Q` is $(B, d)$, `K` is $(T, d)$ and `V` is $(T, d_v)$. The scores are $QK^\top / \sqrt{d}$. The state is the tuple `(m, l, o)`.
- `finish(state)` returns the output, $(B, d_v)$.

The starter has `empty_state(B, d_v)`, the state before the first tile, with $m = -\infty$.

### Example

One query, and two tiles with one key each. The scores are 1 and 3. After the second tile, the first value counts only $e^{-2} \approx 0.135$ as much as the second.

```python
Q = np.array([[1.0]])
state = empty_state(1, 1)
for k, v in ((1.0, 10.0), (3.0, 20.0)):
    state = absorb(state, Q, np.array([[k]]), np.array([[v]]))
    print([part.round(3).tolist() for part in state])
print(finish(state).round(3))
```

```text output
[[1.0], [1.0], [[10.0]]]
[[3.0], [1.135], [[21.353]]]
[[18.808]]
```

### Rules

- The tiles may have different sizes. Each has at least one key.
- Scores may be large, 1000 or more in either direction. No `inf` or `nan` may come out.
- `absorb` returns new arrays. The old state and the tile stay as they are.

### Hints

<details>
<summary>Hint 1: the new measure first</summary>

Find the new largest score for each query from the old $m$ and the scores of the tile. Everything else in the function is measured from this one.

</details>

<details>
<summary>Hint 2: one factor for two sums</summary>

$e^{s - m'} = e^{s - m} \cdot e^{m - m'}$. So the old sums $\ell$ and $o$ are both multiplied by the same number, one for each query. What is it before the first tile, when $m$ is $-\infty$?

</details>

<details>
<summary>Hint 3: shapes</summary>

`o` has one axis more than `m` and `l`. `x[:, None]` gives an array of $B$ numbers the shape $(B, 1)$.

</details>

## Theory

### Why the order does not matter

After all tiles, $m$ is the largest score $M$ of the query, and the sums are $\ell = \sum_j e^{s_j - M}$ and $o = \sum_j e^{s_j - M} v_j$. So

$$\frac{o}{\ell} = \frac{e^{-M} \sum_j e^{s_j} v_j}{e^{-M} \sum_j e^{s_j}} = \sum_j \text{softmax}(s)_j\, v_j$$

and this is attention, to the last digit but rounding. The tiles can come in any order, and even two states that were made on different machines [can be put together](systems-distributed-ring-attention-online-softmax).

### Why divide only once

The first FlashAttention kept the finished average after each tile. To add another tile, it had to multiply it by the old sum again, add, and divide by the new one: two operations for each number of $o$ and each tile, that lead nowhere. A GPU multiplies matrices many times faster than it does anything else, so such small work beside the products counts. Without the division, each tile needs one factor, and at the very end there is one division.

## Explanation

The factor $e^{m - m'}$ is at most 1, since $m'$ is at least $m$. So nothing can overflow. Before the first tile it is $e^{-\infty} = 0$, and the empty state vanishes without a case of its own.

Two mistakes are common. One rescales `l` and forgets `o`, which shows only if a later tile has the larger score. The other measures the new terms from the largest score of the *tile* instead of the new $m'$. Then the tile counts too much whenever the largest score came earlier.

In the kernel, $m$ and $\ell$ are kept until the end for training as well. The backward pass needs only one number for each query, $L = m + \ln \ell$, and with it computes every weight again as $e^{s - L}$.

## Afterwards

<details>
<summary>What has to be kept for each query to compute attention tile by tile?</summary>

The largest score so far, the sum of the exponentials measured from it, and the sum of the values weighted with them.

</details>

<details>
<summary>A new tile brings a larger score. What happens to the sums so far?</summary>

They are multiplied by $e^{\text{old largest} - \text{new largest}}$, so that they are measured from the new one.

</details>

<details>
<summary>When does FlashAttention-2 divide by the sum of the weights?</summary>

Once, after the last tile. Until then it keeps the sum of the weighted values as it is.

</details>
