---
name: inf-attn-grouped-query
title: "Share keys without copying them"
tags: [attention, transformers, inference, broadcasting]
difficulty: Advanced
---

## Statement

In [grouped-query attention](seq-attention-grouped-query-attention), several query heads use the same keys and values. The first way that comes to mind is to copy the shared heads until every query head has its own. The store was made smaller on purpose, and now every step writes the large version again, only to throw it away. Broadcasting does it without a copy, if the axes stand right.

Write `grouped_query_attention(X, W_Q, W_K, W_V, W_O, n_heads, n_kv_heads, mask=None)`. With `H` query heads, `K` shared heads and a width of $w = d / H$ for each:

| array | shape |
|---|---|
| `X`, result | `(T, d)` |
| `W_Q`, `W_O` | `(d, H * w)`, `(d, d)` |
| `W_K`, `W_V` | `(d, K * w)` |
| `mask` | `(T, T)`, 1 where a word may look, 0 where not |

Neighboring query heads form a group: the first `H / K` of them use shared head 0, the next ones head 1, and so on.

[`scaled_dot_product_attention(Q, K, V, mask)`](inf-attn-scaled-dot-product) is there for you. It takes any number of axes in front, and these are broadcast like those of a matrix product.

### Example

Four query heads and two shared heads of width 1, for one word. A word on its own gives itself all the weight, so the result shows whose values each query head got.

```python
X, I = np.array([[1.0, 0, 0, 0]]), np.eye(4)
W_V = np.zeros((4, 2))
W_V[0] = [10, 20]
print(grouped_query_attention(X, I, W_V, W_V, I, n_heads=4, n_kv_heads=2))
```

```text output
[[10. 10. 20. 20.]]
```

### Rules

- `n_kv_heads` divides `n_heads`, and `n_heads` divides `d`.
- Do not copy the shared heads: no `np.repeat`, no `np.tile` and no loop.
- With `n_kv_heads=n_heads` the result is that of [ordinary attention](inf-attn-multi-head). With 1, all heads share one.

### Hints

<details>
<summary>Hint 1: number the query heads twice</summary>

A query head is the third of the second group. If the group and the place in it are axes of their own, which shape do the queries have?

</details>

<details>
<summary>Hint 2: what broadcasting repeats</summary>

An axis of length 1 is used as often as the other array needs it, without a copy. What shape do the keys need beside queries of shape `(K, H / K, T, w)`?

</details>

<details>
<summary>Hint 3: the way back</summary>

The result is `(K, H / K, T, w)`. Groups and places in them stand next to each other, so one `reshape` turns them into `H` heads. After that it goes on as in ordinary attention.

</details>

## Explanation

The queries are cut into `(T, K, H / K, w)`, group first. Keys and values are cut into `(T, K, 1, w)`. When the word axis has moved behind the heads, the matrix product broadcasts the axis of length 1 over the group: every query head of a group reads the same numbers in memory.

The order of the axes decides who shares with whom. As `(T, H / K, K, w)` the queries would have the right number of heads too, and heads 0 and `K` would form a group. With weights that belong together, that is nonsense, and no shape tells you.

In PyTorch, `expand` gives a tensor an axis that is repeated without a copy. Many models then call `reshape` on it, and that does copy, because heads that lie in different places of memory are asked for. That reads well and costs the memory for one layer at a time. Fast kernels go the way of this problem.

## Afterwards

<details>
<summary>How can several heads share a key without a copy?</summary>

Give the queries an axis for the group and one for the place in it, and give the keys the length 1 in the second one. Broadcasting then reuses the same numbers.

</details>

<details>
<summary>Queries of shape (T, H, w) are cut into groups. Why (K, H / K) and not (H / K, K)?</summary>

Neighboring heads form a group. The last axis runs fastest, so the place within the group has to come last.

</details>
