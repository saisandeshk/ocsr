---
name: research-mqa-attention
title: One new word, and one set of keys for all heads
tags: [attention, kv-cache, inference]
difficulty: Intermediate
---

## Statement

With [shared keys and values](inf-attn-multi-query), a model writes faster, because the cache that it reads for every word is much smaller. The attention over a whole text shows nothing of that. It shows when the model writes: one new word comes in for each conversation, its key and its value join the cache, and all heads ask the same set.

Write one step for a batch. With $B$ conversations, $H$ heads and $d$ numbers for each head:

- `new_cache(B, longest, d)` returns the empty cache, a dict with `"keys"` and `"values"`, both arrays of zeros $(B, \text{longest}, d)$, and `"length"`, which is 0.
- `step(x, cache, W_Q, W_K, W_V, W_O)` takes the new word of each conversation, $(B, D)$. It computes for each word its queries $x W_Q$ for all heads, its key $x W_K$ and its value $x W_V$. Key and value are written into the next free place of the cache, and its length grows by 1. Then each head compares its query with all keys that are there by now, that of the word itself included:

$$\text{out}_h = \text{softmax}\left(\frac{q_h K^\top}{\sqrt d}\right) V$$

  The results of the heads stand side by side, $(B, H d)$, and are multiplied with $W_O$. Return $(B, D)$.

| | shape |
| --- | --- |
| `W_Q` | $(D, H \cdot d)$, the first $d$ columns belong to the first head |
| `W_K`, `W_V` | $(D, d)$ |
| `W_O` | $(H \cdot d, D)$ |

### Example

Three words, one after the other, in two conversations. The cache holds an eighth of what eight heads with their own keys would need.

```python
rng = np.random.default_rng(0)
D, H, d = 16, 8, 4
W_Q, W_K, W_V = (rng.normal(size=(D, n)) for n in (H * d, d, d))
W_O = rng.normal(size=(H * d, D))
cache = new_cache(2, longest=100, d=d)
for word in rng.normal(size=(3, 2, D)):
    out = step(word, cache, W_Q, W_K, W_V, W_O)
print(out.shape, cache["length"], cache["keys"].size)
print(np.count_nonzero(cache["keys"].any(axis=2), axis=1))
```

```text output
(2, 16) 3 800
[3 3]
```

### Rules

- `step` changes the cache in place. If it is full already, raise a `ValueError` before anything is changed.
- Only the places in use take part. What stands behind them must not matter.
- Scores can be 1,000 apart without an overflow.
- No loop over conversations or heads.

### Hints

<details>
<summary>Hint 1: the shapes of one step</summary>

The queries of a word can be seen as $(B, H, d)$, and the keys in use as $(B, t, d)$. Which matrix product gives the scores $(B, H, t)$?

</details>

<details>
<summary>Hint 2: where a mask would stand</summary>

There is no mask here. Everything in the cache is older than the new word, or is the word itself.

</details>

## Theory

### What is saved, and what is not

For each new word, the model computes $H$ queries, one key and one value. That is a little less arithmetic than before. The large difference is in what is *read*: a cache with one set of $d$ numbers per word instead of $H$. For 32 heads and a text of 8,000 words, that is 2 MB per layer in place of 64.

A card that writes one word at a time waits for its memory nearly all of the time. So the saving goes straight into speed.

### Why the heads are still different

All heads look at the same keys, but each asks another question. One can look for the last noun and another one for the previous word, as long as a single key describes a word well enough for both. That is the restriction, and it costs a little quality. A [few sets](seq-attention-grouped-query-attention) in place of one are what most models have chosen.

## Explanation

The matrix product `q @ K.swapaxes(1, 2)` treats the heads as the rows of a matrix. So all heads of a conversation are one product with the same keys, for which there is a fast routine. With keys of its own for each head, there would be $H$ separate small products of a vector with a matrix.

The cache is reserved for the longest text at the start. Writing into a slice of it copies only the new row. The slice `keys[:, :t]` is a view and costs nothing.

If the length were counted up before the check, a full cache would be broken after the error. Check first, change later: this order is worth getting used to.

## Afterwards

<details>
<summary>Why does multi-query attention write faster, although it computes nearly as much?</summary>

For every new word, the whole cache is read. With one set of keys and values for all heads, it is smaller by the number of heads.

</details>

<details>
<summary>All heads share the same keys. How can they still look at different words?</summary>

Each head has its own query. The same keys give other scores for another question.

</details>
