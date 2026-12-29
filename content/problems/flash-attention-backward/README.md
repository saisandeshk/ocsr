---
name: flash-attention-backward
title: Exact gradients of attention, without the weights (FlashAttention, backward)
tags: [attention, backpropagation, memory]
difficulty: Mastery
---

## Statement

The gradient of attention needs the attention weights, $N^2$ numbers for each head. For $N = 100{,}000$ words, that is 10 billion numbers, and training would end there. FlashAttention computes the forward pass [in blocks](txf-modern-flash-attention) and throws the weights away. In the backward pass it needs them again. Remarkably, one number per word is enough to get them back, and the gradients are exact.

One head has the queries `Q`, the keys `K`, both `(N, d)`, and the values `V`, `(N, v)`. Each word looks at itself and at the words before it. With $S_{ij} = Q_i \cdot K_j / \sqrt{d}$, for $j \le i$:

$$L_i = \ln \sum_{j \le i} e^{S_{ij}} \qquad P_{ij} = e^{S_{ij} - L_i} \qquad O_i = \sum_{j \le i} P_{ij} V_j$$

Write two functions that never hold more than one *tile* of the weights: `block` queries times `block` keys.

- `flash_forward(Q, K, V, block)` returns `O`, `(N, v)`, and `L`, `(N,)`.
- `flash_backward(Q, K, V, O, L, dO, block)` returns `(dQ, dK, dV)`, the gradients of the loss at `Q`, `K` and `V`, each with the shape of its matrix. `dO`, `(N, v)`, is the gradient of the loss at `O`. `O` and `L` are the results of the forward pass.

If all of $P$ were there, the gradients would be

$$dV = P^\top dO \qquad dP = dO\, V^\top \qquad dS_{ij} = P_{ij} \Big(dP_{ij} - \sum_{k} P_{ik}\, dP_{ik}\Big)$$
$$dQ = dS\, K / \sqrt{d} \qquad dK = dS^\top Q / \sqrt{d}$$

The sum over $k$ is the difficult part. It goes over the whole row, and you hold only one tile.

### Example

First the gradients of a small text, compared with small changes of one entry. Then the memory for 3,000 words. One matrix with all weights would have 72 MB.

```python
rng = np.random.default_rng(0)
Q, K, V, dO = (rng.normal(size=(7, 4)) for _ in range(4))
O, L = flash_forward(Q, K, V, block=3)
dQ, dK, dV = flash_backward(Q, K, V, O, L, dO, block=3)
for changed, slope in ((Q, dQ), (K, dK), (V, dV)):
    changed[2, 1] += 1e-6
    moved = flash_forward(Q, K, V, block=3)[0]
    changed[2, 1] -= 1e-6
    print(round(slope[2, 1], 5), round(((moved - O) * dO).sum() / 1e-6, 5))

import tracemalloc
Q, K, V, dO = (rng.normal(size=(3000, 16)) for _ in range(4))
tracemalloc.start()
O, L = flash_forward(Q, K, V, block=64)
flash_backward(Q, K, V, O, L, dO, block=64)
print(tracemalloc.get_traced_memory()[1] // 10**6, "MB")
```

```text output
-0.07164 -0.07164
-0.30157 -0.30157
-0.17515 -0.17515
1 MB
```

### Rules

- The arrays have the type `float64`. `N` does not have to be a multiple of `block`, and `block` can be larger than `N`.
- A test measures the memory: beside the results, there is room for some tiles and some arrays of the size of `Q`. Tiles that lie completely in the future are not computed at all.
- Scores can be large, a thousand and more. Then $e^S$ overflows, while $L$, $P$ and the gradients are ordinary numbers.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the sum over the whole row</summary>

Put $dP_{ik} = dO_i \cdot V_k$ into $\sum_k P_{ik}\, dP_{ik}$. The vector $dO_i$ does not depend on $k$, so it can go in front of the sum. Have you seen what is left behind it before?

</details>

<details>
<summary>Hint 2: large scores in the forward pass</summary>

Keep for each query the largest score so far, $m$, and the sums of $e^{S - m}$ and $e^{S - m} V$. If a later tile has a larger score, both sums get the same factor. What is $L$ in the end?

</details>

<details>
<summary>Hint 3: the loops of the backward pass</summary>

Two loops, over blocks of queries and over blocks of keys up to the same place. From one tile you get a part of `dV`, a part of `dK` and a part of `dQ`. Each of these three is a sum over tiles.

</details>

## Theory

### One number per word is enough

$P_{ij} = e^{S_{ij} - L_i}$ needs the score of this one pair and the number $L_i$. The score can be computed again from $Q_i$ and $K_j$, which are there anyway. So any tile of $P$ can be made at any time, and nothing else about its row has to be known.

For the correction in $dS$ one needs a sum over the row:

$$\sum_k P_{ik}\, dP_{ik} = \sum_k P_{ik}\, (dO_i \cdot V_k) = dO_i \cdot \sum_k P_{ik} V_k = dO_i \cdot O_i$$

The forward pass has already computed that sum. It is its output.

## Explanation

The multiplications for the scores are done twice, once forward and once backward. So this is a trade of work for memory, and one would expect it to be slower. On a GPU it is faster. The chip can compute much faster than it can fetch numbers from its main memory, and a tile fits into the small memory next to the arithmetic. What is not stored does not have to be written and read.

Going back with differences or with a stored matrix gives the same numbers to the last few bits. No approximation is hidden here, in contrast to methods that leave out some of the weights.

Each tile adds to `dQ` for its queries and to `dK` and `dV` for its keys. In one process that is no problem. On a GPU many tiles are computed at the same time, and either the queries or the keys are shared between them. So their sums need additions that cannot get lost, or a second pass.

The usual mistake is to take the sum over $k$ over the tile only. With one single block, everything is right, and with more of them the gradients are wrong by an amount that looks like noise.

## Afterwards

<details>
<summary>What does FlashAttention keep from the forward pass for the backward pass?</summary>

The output O and one number per query, the logarithm of the sum of the exponentials of its scores. Together with Q, K and V this is enough.

</details>

<details>
<summary>Why does the sum over the row of P ⊙ dP not need the row?</summary>

Since dP is the product of dO with the values, the sum is dO · O for this query, and the output O is stored.

</details>

<details>
<summary>Why can it be faster to compute the weights twice?</summary>

The time goes into moving numbers between the large memory and the chip. A small tile can stay on the chip, and the full matrix cannot.

</details>
