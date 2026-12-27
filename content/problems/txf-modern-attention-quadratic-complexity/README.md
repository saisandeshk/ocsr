---
name: txf-modern-attention-quadratic-complexity
title: "At which length attention takes over"
tags: [transformers, performance]
difficulty: Beginner
---

## Statement

In a transformer with short texts, the feed-forward layers do most of the work. In one with long texts it is attention, because every word looks at every word. Somewhere in between lies the length at which attention takes over, and you can find it with a pencil. These counts decide what is worth making faster.

Count a multiplication with its addition as 2 operations, so a product of a matrix `(a, b)` with a matrix `(b, c)` costs $2abc$. Then, for `T` words with vectors of `d` numbers:

| function | what it counts |
|---|---|
| `attention_compute_cost(seq_len, d_model)` | the scores of all pairs of words, $Q K^\top$ |
| `ffn_compute_cost(seq_len, d_model, d_ff)` | the first of the two products of the feed-forward layer |
| `attention_memory_elements(seq_len, num_heads)` | the weights of all heads, as a number of elements |
| `longest_context(memory, num_heads, bytes_per_number)` | the largest `T` whose weights fit into `memory` bytes |

All results are of type `int`.

### Example

A model with vectors of 768 numbers and a feed-forward layer four times as wide. With 1000 words, attention is the smaller part. With 10 000 it is the larger one, and the weights of its 12 heads take 4.8 gigabytes in float32.

```python
for T in (1_000, 10_000):
    attention = attention_compute_cost(T, 768)
    ffn = ffn_compute_cost(T, 768, 3072)
    print(T, round(attention / ffn, 2))
print(attention_memory_elements(10_000, 12) * 4 / 1e9)
print(longest_context(16 * 10**9, num_heads=12, bytes_per_number=2))
```

```text output
1000 0.33
10000 3.26
4.8
25819
```

### Rules

- The scores of several heads cost as much as those of one head with the full vectors, so the number of heads does not appear in the first function.
- `longest_context` is exact: `T` words fit, and `T + 1` do not. That holds for memories so large that a float cannot hold their number exactly.
- No NumPy is needed.

### Hints

<details>
<summary>Hint 1: shapes give costs</summary>

Which shapes do $Q$ and $K^\top$ have? And the vectors and the first weight of the feed-forward layer? Put them into $2abc$.

</details>

<details>
<summary>Hint 2: turn the count round</summary>

The weights take $H \cdot T^2 \cdot \text{bytes}$. How large may $T^2$ be? First divide with whole numbers, then take the root.

</details>

<details>
<summary>Hint 3: a root without a float</summary>

`int(math.sqrt(n))` goes through a float with 53 bits. For large `n` it can be one off, up or down. The module `math` has a root for whole numbers.

</details>

## Explanation

$Q$ is `(T, d)` and $K^\top$ is `(d, T)`, so the scores cost $2T^2 d$. For the first product of the feed-forward layer it is $2 T d \cdot d_{ff}$. The ratio is

$$\frac{2 T^2 d}{2 T d\, d_{ff}} = \frac{T}{d_{ff}}$$

So attention takes over where the text gets longer than the hidden layer is wide: at about 3000 words for this model. That is a rule to keep. The full layers have a second product each, which is as large as the first, and the ratio stays. The products with the matrices for queries, keys and values grow with $T$ alone and are left out here.

Twice the length costs four times the attention and twice the feed-forward layer. The memory for the weights grows as fast, and in practice it was the first wall. [Flash attention](txf-modern-flash-attention) took it away: it never holds the weights. The number of operations stays the same with it. To lower that as well, a model has to look at fewer words, for example through [a window](txf-modern-sliding-window-attention).

`math.isqrt` returns the root rounded down, with whole numbers only. `int(math.sqrt(n))` is right for small numbers and fails without notice for large ones.

## Afterwards

<details>
<summary>At which length does attention cost more than the feed-forward layer?</summary>

When the text has more words than the hidden layer of the feed-forward layer has numbers, usually $4d$.

</details>

<details>
<summary>A text gets twice as long. How do the costs of attention and of the feed-forward layer change?</summary>

Attention costs four times as much, in time and in memory for its weights. The feed-forward layer costs twice as much.

</details>
