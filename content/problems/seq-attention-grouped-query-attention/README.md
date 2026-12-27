---
name: seq-attention-grouped-query-attention
title: "Several queries share one key"
tags: [transformers, attention, inference]
difficulty: Intermediate
---

## Statement

A model that writes text keeps the keys and values of all tokens so far, for every layer and every head. For long texts this store gets larger than the model itself. Grouped-query attention makes it smaller: neighboring query heads form a group and share one head of keys and values. Llama 3 with 8 billion parameters has 32 query heads and 8 heads of keys and values, so its store is a quarter of the usual size.

**The copies.** `repeat_kv_heads(x, num_repeats)` takes `(B, K, T, d)` and returns `(B, K * num_repeats, T, d)`. Every head is followed by its own copies.

**The attention.** `grouped_query_attention(query, key, value, num_query_heads, num_kv_heads, mask=None)` cuts the vectors into heads, gives every query head the keys and values of its group, and attends. With `H` query heads and `K` heads of keys and values, `d` numbers each:

| array | shape |
|---|---|
| `query` | `(B, T_q, H * d)` |
| `key`, `value` | `(B, T_k, K * d)` |
| `output` | `(B, H, T_q, d)` |
| `weights` | `(B, H, T_q, T_k)` |

It returns `(output, weights)`. `split_heads` and `scaled_dot_product_attention` are there for you.

```text
H = 4 query heads     q0  q1  q2  q3
                       \  /    \  /
K = 2 shared heads      k0      k1
```

### Example

Two heads that hold 1 and 2, each needed by two query heads. The copies stand side by side, as in the drawing.

```python
x = np.array([1.0, 2.0]).reshape(1, 2, 1, 1)
print(repeat_kv_heads(x, 2).ravel())
query, key = np.ones((1, 5, 4 * 3)), np.ones((1, 7, 2 * 3))
output, weights = grouped_query_attention(query, key, key, 4, 2)
print(output.shape, weights.shape)
```

```text output
[1. 1. 2. 2.]
(1, 4, 5, 3) (1, 4, 5, 7)
```

### Rules

- If `num_query_heads` cannot be divided by `num_kv_heads`, raise a `ValueError`.
- With as many heads of keys as of queries, it is ordinary multi-head attention. With one, all queries share it.
- The mask fits `(B, H, T_q, T_k)` and is added to the scores.
- No loop. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two numbers of heads</summary>

`split_heads(x, num_heads)` cuts any last axis into equal parts. Which number of heads belongs to the query, and which to the key? How long is a part in each case?

</details>

<details>
<summary>Hint 2: the order of the copies</summary>

Query heads 0 and 1 are the first group and need the shared head 0. So the copies have to come as 0, 0, 1, 1 and not as 0, 1, 0, 1. NumPy has a function for each of these orders.

</details>

<details>
<summary>Hint 3: how many copies</summary>

After copying there must be one head of keys for each query head. How many copies does each of the `K` heads need?

</details>

## Explanation

`np.repeat` copies each element next to itself, `np.tile` copies the whole row behind itself. Both give the right shape. With `tile`, query head 1 would use the keys that were trained for query head 2. If you load the weights of a finished model into such a layer, it runs and writes nonsense.

Copying makes the computation the same as before, and the store is still small, since only the `K` heads are kept and the copies live for one step. You can do without them: with the queries as `(B, K, H / K, T_q, d)` and the keys as `(B, K, 1, T_k, d)`, broadcasting shares each key among its group.

What is saved are the matrices for keys and values and, above all, the store and the time to read it. The scores cost the same as before, because each query still meets every position. Models with a single shared head (multi-query attention) lose a little quality. A few groups lose hardly any, and that is why many large models use them.

## Afterwards

<details>
<summary>What does grouped-query attention make smaller?</summary>

The store of keys and values that a model needs while it writes. With 32 query heads and 8 shared ones it is a quarter. The number of scores stays the same.

</details>

<details>
<summary>Why `repeat` and not `tile`, when the shared heads are copied?</summary>

Neighboring query heads form a group, so the copies of a head have to stand side by side: 0, 0, 1, 1.

</details>

<details>
<summary>Which attention do you get with one shared head, and with as many as there are query heads?</summary>

Multi-query attention with one, and ordinary multi-head attention with all.

</details>
