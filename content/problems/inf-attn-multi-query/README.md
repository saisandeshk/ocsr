---
name: inf-attn-multi-query
title: One set of keys and values for all heads
tags: [attention, inference, kv-cache]
difficulty: Intermediate
---

## Statement

While a model writes, it keeps the keys and values of every token so far, and for every new token it reads all of them. With [many heads](seq-attention-mha-split-heads), each with keys and values of its own, this cache gets larger than the time allows. *Multi-query attention*, from 2019, lets the heads share. Each head still asks its own question, but all of them look into the same keys and take from the same values. With $H$ heads, the cache is $H$ times smaller.

Write `multi_query_attention(X, W_Q, W_K, W_V, W_O, n_heads, mask=None)` for one sequence of $T$ tokens. With $D$ numbers for each token and $d$ for each head:

| | shape | |
| --- | --- | --- |
| `X` | $(T, D)$ | the tokens |
| `W_Q` | $(D, H \cdot d)$ | the first $d$ columns belong to the first head, and so on |
| `W_K`, `W_V` | $(D, d)$ | one set for all heads |
| `W_O` | $(H \cdot d, D)$ | mixes the results of the heads, set side by side |

Every head computes $\text{softmax}(Q_h K^\top / \sqrt{d})\, V$ with its own $Q_h$. Put the results beside each other in the order of the heads and multiply them by `W_O`. The result is $(T, D)$.

### Example

Two heads that share. The first asks for keys like the first token, the second for keys like the second. The values are 1 and 2.

```python
X = np.eye(2)
W_Q = np.array([[9.0, 0.0], [9.0, 0.0]])
W_K, W_V = np.array([[1.0], [-1.0]]), np.array([[1.0], [2.0]])
print(multi_query_attention(X, W_Q, W_K, W_V, np.eye(2), 2).round(3))
print(multi_query_attention(X, -W_Q, W_K, W_V, np.eye(2), 2).round(3))
```

```text output
[[1.  1.5]
 [1.  1.5]]
[[2.  1.5]
 [2.  1.5]]
```

### Rules

- `mask` fits the shape $(T, T)$. Where it is 0, the query of this row may not look at the key of this column. Each query may look at one key at least. Without a mask, all is allowed.
- The starter brings [`softmax_last_axis`](seq-attention-softmax-last-axis) along.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which arrays have an axis for the heads?</summary>

The queries have the shape $(H, T, d)$, after they have been cut into heads. The keys and values have only $(T, d)$. What does `@` do with a stack of matrices on one side and a single one on the other?

</details>

<details>
<summary>Hint 2: cutting and putting together</summary>

From $(T, H \cdot d)$ to $(T, H, d)$ is a `reshape`. Then two axes change places. At the end, the same two steps are taken backward, in the opposite order.

</details>

<details>
<summary>Hint 3: hiding</summary>

A score of $-\infty$ gets the weight 0 in the softmax. `np.where` puts it where the mask is 0.

</details>

## Theory

### What sharing saves

For each token, the cache holds a key and a value for each head: $2Hd$ numbers for each layer, or $2d$ if all heads share. A model with 32 layers, 32 heads of 128 numbers and 16 bits has 512 KiB for each token, and 16 KiB with sharing. For 8,192 tokens this is 4 GiB or 128 MiB.

It is not only the room. [One step of writing](inf-prefill-decode-bottleneck) lasts as long as the reading does, and the cache is part of what has to be read. For long texts and large batches, it is the larger part.

### What sharing costs

A head can no longer decide what a token shows to it. It can only choose where to look. The quality falls a little, which is why most models today take the way in between: *grouped-query attention*, where for instance 32 heads share 8 sets of keys and values.

## Explanation

`Q @ K.T` has $(H, T, d)$ on the left and $(d, T)$ on the right. NumPy uses the single matrix for every head, so no copies are needed. In frameworks one often sees `repeat` or `expand` for this. It is the same calculation, and `expand` takes no memory either.

`d` comes from the shape of `W_K`, not from $D / H$. The two are often the same, but nothing says that they have to be.

A `reshape` straight from $(H, T, d)$ to $(T, H \cdot d)$ has the right shape and mixes tokens with heads. The axes have to change places first.

## Afterwards

<details>
<summary>What do the heads share in multi-query attention, and what do they keep for themselves?</summary>

They share the keys and values. Each head has queries of its own.

</details>

<details>
<summary>Why does multi-query attention make writing faster, even though the number of heads stays the same?</summary>

For each new token, the whole cache of keys and values has to be read. With one shared set it is smaller, by a factor of the number of heads.

</details>
