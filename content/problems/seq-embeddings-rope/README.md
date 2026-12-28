---
name: seq-embeddings-rope
title: "RoPE: turn a vector by its position"
tags: [transformers, embeddings, positions, attention]
difficulty: Intermediate
---

## Statement

Attention compares a query with every key by a dot product, and this number does not say where the two words stand. Rotary position embedding, RoPE, puts the place into the comparison itself. It takes the numbers of a query or key in pairs, sees each pair as a point in the plane, and turns it. The further back in the text, the larger the angle. If a query and a key are both turned, their dot product depends only on how far apart they are.

Pair $i$ has a speed of its own. At position $m$ its angle is

$$\alpha_{m,i} = m \cdot 10000^{-2i/d} \qquad i = 0, \dots, d/2 - 1$$

and the pair $(a, b)$ becomes $(a\cos\alpha - b\sin\alpha,\;\; a\sin\alpha + b\cos\alpha)$.

- `compute_rope_angles(seq_len, dim)` returns the angles of all positions and pairs, `(seq_len, dim / 2)`.
- `apply_rope(x, angles)` turns `x` of shape `(..., seq_len, dim)`, with any number of axes in front, such as batch and heads. It returns the same shape.

Pairs are neighbors: numbers 0 and 1, numbers 2 and 3, and so on.

### Example

Two pairs. The first turns by one radian per position, the second a hundred times slower. Below, the same query and the same key stand at different places. What counts is the distance.

```python
print(compute_rope_angles(3, 4))
q, k = np.array([1.0, 0.5, 0.3, 2.0]), np.array([0.8, -1.0, 1.5, 0.2])
angles = compute_rope_angles(200, 4)
for m, n in ((5, 2), (103, 100), (103, 2)):
    score = apply_rope(q, angles[m]) @ apply_rope(k, angles[n])
    print(m, n, round(score, 4))
```

```text output
[[0.   0.  ]
 [1.   0.01]
 [2.   0.02]]
5 2 0.2669
103 100 0.2669
103 2 -2.4028
```

### Rules

- `dim` is even.
- No loops, and nothing is turned by a matrix of size `dim` × `dim`.
- The result has the dtype of `x`, for example `float32`. `x` stays as it was.

### Hints

<details>
<summary>Hint 1: a table from two lists</summary>

An angle is a position times a speed. How do you get all products of `seq_len` positions and `dim / 2` speeds at once?

</details>

<details>
<summary>Hint 2: all first numbers, all second numbers</summary>

You need $a$ of every pair and $b$ of every pair. With which step do you go along the last axis?

</details>

<details>
<summary>Hint 3: old values</summary>

Both new numbers need both old ones. If you write into an array that you still read from, what does the second formula see?

</details>

## Theory

### Why only the distance counts

Write a pair as a complex number $z = a + ib$. Turning by $\alpha$ is a product with $e^{i\alpha}$. The dot product of two pairs is the real part of $z_q \overline{z_k}$. After the rotations it becomes

$$\text{Re}\left(z_q e^{i m\theta}\; \overline{z_k e^{i n\theta}}\right) = \text{Re}\left(z_q \overline{z_k}\; e^{i(m - n)\theta}\right)$$

Only $m - n$ is left. A model that has learned "look at the word three places back" can do so anywhere in the text.

### Why many speeds

A single fast pair would look the same after one full turn, and position 0 could hardly be told from position 6. A slow pair hardly changes between neighbors. Together they work like the hands of a clock: the fast ones for the exact place, the slow ones for the region.

## Explanation

The angles are an outer product, positions as a column times speeds as a row. `apply_rope` picks all first and all second numbers of the pairs with a step of 2 and computes both formulas from the old values. `np.stack(..., axis=-1)` puts each new pair side by side, and `reshape` brings back the shape of `x`.

A rotation does not change the length of a vector. So RoPE does not make queries or keys larger, in contrast to adding an embedding.

Only queries and keys are turned, never the values: the place should decide who is looked at, not what is read. And nothing is learned here, all angles are fixed.

Two layouts are in use, and they do not mix. This one, with neighbors as pairs, is in the original paper and in Meta's code for Llama. The `transformers` library pairs number $i$ with number $i + d/2$. Weights have to be reordered from one to the other.

## Afterwards

<details>
<summary>What does RoPE do to a query or key?</summary>

It takes the numbers in pairs and turns each pair by an angle that is the position times a speed of its own.

</details>

<details>
<summary>What does the score of a query and a key depend on after RoPE?</summary>

On the two vectors and on the distance of their positions, not on the positions themselves.

</details>

<details>
<summary>Which of query, key and value are turned?</summary>

Query and key. The value stays, because the position should only decide where to look.

</details>
