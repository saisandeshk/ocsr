---
name: inf-kv-rope-decoding
title: "RoPE while writing: turn once, at the right place"
tags: [inference, kv-cache, positions, attention]
difficulty: Advanced
---

## Statement

When a model writes, it sees one new word at a time, and keeps the keys and values of all earlier words in a cache. [RoPE](seq-embeddings-rope) turns queries and keys by their position. A key gets its angle once, when it is stored. The new word needs its own place in the text, and this is where programs go wrong: the place is not always the length of the cache. A cache of limited size has thrown its oldest entries away, and the text is longer than what is left of it.

- `apply_rope(x, position, base=10000.0)` turns neighboring pairs of numbers. `x` is either one vector `(d,)` with a single `position`, or `(T, d)` with a list of `T` positions, in any order. Pair $i$ turns by $m \cdot \text{base}^{-2i/d}$ at position $m$.
- `decode_step(x, position, K, V, W_Q, W_K, W_V)` handles one new word in one attention head. `x` is its vector `(d_model,)` and `position` its place in the text. `K` and `V` are the cache, `(t, d)` each, with keys that are turned already. It returns `(out, K, V)`: the output `(d,)`, and the cache with one more row.

The output is attention of the new word over the whole cache and itself: scores $q \cdot k_j / \sqrt{d}$, softmax, weighted sum of the values. `softmax_last_axis(Z)` is there for you.

### Example

The first word finds an empty cache. For the third one, the oldest entry has been dropped, so the cache has one row while the position is 2.

```python
rng = np.random.default_rng(0)
W_Q, W_K, W_V = rng.normal(size=(3, 4, 4))
X = rng.normal(size=(3, 4))
K = V = np.empty((0, 4))
for position, x in enumerate(X):
    K, V = K[-1:], V[-1:]
    out, K, V = decode_step(x, position, K, V, W_Q, W_K, W_V)
    print(position, K.shape, out.round(3))
print(apply_rope(np.array([1.0, 0.0]), 1).round(4))
```

```text output
0 (1, 4) [-1.916  1.724  0.137  0.515]
1 (2, 4) [-0.372 -0.143 -0.238  0.626]
2 (2, 4) [ 1.071 -1.839 -1.217 -0.05 ]
[0.5403 0.8415]
```

### Rules

- `d` is even.
- The keys in the cache are used as they are. Values are never turned.
- The arrays that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: one word is a list of one</summary>

A single vector with one position is the case `T = 1`. How do you treat both without writing the formula twice?

</details>

<details>
<summary>Hint 2: store first, then look</summary>

The new word also looks at itself. When does its own key have to be in the cache?

</details>

<details>
<summary>Hint 3: what is turned</summary>

Of the three vectors that the new word has, two are turned. By which angle, and which of them is stored?

</details>

## Theory

### Why a key never has to be turned again

The score of a query at position $m$ and a key at position $n$ is

$$(R_m q) \cdot (R_n k) = q \cdot R_{n - m}\, k$$

The distance grows with every new word, so one might think that all keys have to be turned a little further each time. They need not. The new query is turned by its own full angle, and the difference comes out by itself. The cost of a step stays one rotation, however long the text is.

This only works if all keys were turned by their true positions. If the new word gets the length of a shortened cache as its position, it seems to stand right behind words that are really far away, or even at the same place as one of them.

## Explanation

`apply_rope` builds the angles from the positions that it is given, not from the number of rows. `np.atleast_1d` turns a single position into a list of one, and a vector `(d,)` fits `(1, d / 2)` angles by broadcasting. The result only has to get back the shape of `x`.

`decode_step` first computes the three vectors, turns two of them, appends to the cache, and then attends. No mask is needed: the cache holds only what came before.

A program that passes `len(K)` as the position gives the right results in every test with a full cache, and becomes wrong at the moment when the first entry is dropped. The text then slowly falls apart, and nothing reports an error. That is why the position is an argument here. The models in `transformers` take it as `position_ids`, for the same reason.

StreamingLLM does the opposite on purpose: it numbers the entries of the shortened cache anew, all of them, so that positions never grow beyond what the model has seen in training. For that, the cache holds keys that are not turned yet, or they are turned back by the difference.

## Afterwards

<details>
<summary>Must the keys in a cache be turned again for each new word?</summary>

No. Each key is turned once by its own position. Turning the new query by its position is enough, since only the difference counts.

</details>

<details>
<summary>What is the position of the next word?</summary>

The number of words before it in the text. It equals the length of the cache only as long as nothing was dropped.

</details>
