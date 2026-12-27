---
name: txf-modern-flash-attention
title: "Attention that never holds all its weights"
tags: [transformers, attention, performance]
difficulty: Advanced
---

## Statement

For a text of 10 000 words, a single head has 100 million weights. They are used once, for a weighted mean, and thrown away. Flash attention computes the same mean without ever holding them all: it takes the keys in blocks, and for every query it keeps three things from block to block. That made long texts possible, and every library for transformers has it today.

Write `flash_attention(query, key, value, block_size, mask=None)`. It returns the same as [ordinary attention](seq-attention-scaled-dot-product), only the output, `(..., T_q, d_v)`. `query` is `(..., T_q, d_k)`, `key` is `(..., T_k, d_k)` and `value` is `(..., T_k, d_v)`. The mask fits `(..., T_q, T_k)` and is added to the scores.

A softmax needs the sum over **all** keys, and it subtracts the largest score of all of them, which you do not know yet while you are at the first block. So keep, for each query, over the keys that you have seen:

$$m = \max_j z_j \qquad s = \sum_j e^{z_j - m} \qquad o = \sum_j e^{z_j - m}\, v_j$$

When the next block has a larger score, $m$ grows, and what you have summed so far has to be corrected. At the end, the result is $o / s$.

### Example

Three blocks of two keys. The result is that of ordinary attention, although no more than two weights for each query were there at any time.

```python
rng = np.random.default_rng(0)
q = rng.normal(size=(2, 4))
k, v = rng.normal(size=(6, 4)), rng.normal(size=(6, 3))
scores = q @ k.T / 2
weights = np.exp(scores) / np.exp(scores).sum(axis=1, keepdims=True)
print((weights @ v).round(4))
print(flash_attention(q, k, v, block_size=2).round(4))
```

```text output
[[ 0.7618  0.7988  0.2586]
 [ 0.8516  1.0554 -0.1653]]
[[ 0.7618  0.7988  0.2586]
 [ 0.8516  1.0554 -0.1653]]
```

### Rules

- Never hold an array with all `T_q * T_k` weights or scores. A test measures the memory.
- The last block may be shorter than `block_size`, and `block_size` may be larger than `T_k`.
- Scores may be large: use the largest score seen **so far**, and nothing overflows.
- The mask may hide a whole block from a query, the first one too. Then its largest score is $-\infty$, and $-\infty - (-\infty)$ is `nan`. Every query sees at least one key in the end.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the correction</summary>

You have $s$ and $o$ for an old maximum $m$, and now there is a larger one, $m'$. Which factor turns $e^{z - m}$ into $e^{z - m'}$? It is the same for all terms, so you can apply it to the sums.

</details>

<details>
<summary>Hint 2: the start</summary>

Before the first block, nothing has been seen. What are the maximum, the sum and the output of nothing? Which factor does your correction give for such a start?

</details>

<details>
<summary>Hint 3: a query that has seen nothing yet</summary>

As long as every key was hidden, the maximum is still $-\infty$ and cannot be subtracted. The sums are 0 then, whatever you subtract. So take any finite number in its place for this one step, for example 0.

</details>

## Theory

### Why the correction is exact

Let $m$ be the largest score so far and $m' \ge m$ the one after the next block. For each term already summed,

$$e^{z_j - m'} = e^{z_j - m}\, e^{m - m'}$$

The factor $e^{m - m'}$ does not depend on $j$, so it can be applied to the whole sum. It lies between 0 and 1, so nothing can overflow. At the end $m$ is the maximum over all keys, and $s$ and $o$ are what ordinary attention computes at once. Their ratio is the weighted mean.

## Explanation

In each round there are only the scores of one block, `(..., T_q, block_size)`. The three running values have one row for each query. So the memory grows with `T_q` and no longer with `T_q * T_k`.

The step that is forgotten is `shift`. With a causal mask the first query sees only the first key, and with [a window](txf-modern-sliding-window-attention) a late query does not see the first blocks at all. For these, the maximum is still $-\infty$, and subtracting it from itself fills the row with `nan`, which then stays to the end. With 0 in its place, `exp` gives 0 for all hidden keys, and the sums stay 0 until something is seen.

The number of operations is the same as before, even a few more. It is faster all the same: the weights of one block fit into the small, fast memory of the processor, and moving data to and from the large memory was what took the time. The real algorithm cuts the queries into blocks too, and runs on the graphics processor itself. In PyTorch it is one of the ways in which `scaled_dot_product_attention` can work, and that is why this function does not return the weights: they never exist all at once.

### Complexity

- Time: $O(T_q \cdot T_k \cdot (d_k + d_v))$, as before.
- Space: $O(T_q \cdot (\text{block\_size} + d_v))$ beside the inputs, instead of $O(T_q \cdot T_k)$.

## Afterwards

<details>
<summary>Which three values does flash attention keep for each query from block to block?</summary>

The largest score so far, the sum of the exponentials relative to it, and the sum of the values weighted with them.

</details>

<details>
<summary>What do you do with the sums when a later block has a larger score?</summary>

Multiply them by $e^{m - m'}$, where $m$ is the old maximum and $m'$ the new one.

</details>

<details>
<summary>Does flash attention save operations?</summary>

No. It computes every score, and the result is exact. It saves memory, and with it the time to move the weights to and fro.

</details>
