---
name: lm-additive-attention
title: "A small network that scores"
tags: [attention, translation]
difficulty: Intermediate
---

## Statement

The first attention was built for translation. A network wrote the translation word by word, and before each word it looked back at the sentence and asked: which words matter now? It did not multiply query and key, since their vectors came from two different networks and had different lengths. It let a small network with one hidden layer judge every pair.

Write `additive_attention(query, keys, W_q, W_k, v)` for one query and `T` keys. The score of key $j$ is

$$s_j = v \cdot \tanh(q\, W_q + k_j\, W_k)$$

A softmax over the $T$ scores gives the weights, and the result is the mean of the keys with these weights. Here the keys are the values as well.

| array | shape | |
|---|---|---|
| `query` | `(d_q,)` | the state of the network that writes |
| `keys` | `(T, d_k)` | a vector for each word that was read |
| `W_q`, `W_k` | `(d_q, a)`, `(d_k, a)` | bring both to the same length `a` |
| `v` | `(a,)` | turns the hidden layer into one number |

It returns `(context, weights)`, `(d_k,)` and `(T,)`.

### Example

A query with one number and two keys with two. The hidden layer has one number: the query plus the first number of the key. For the second key they cancel, so its score is 0, and the first one gets three quarters.

```python
query, keys = np.array([-1.0]), np.array([[3.0, 0.0], [1.0, 8.0]])
W_q, W_k = np.array([[1.0]]), np.array([[1.0], [0.0]])
v = np.array([np.log(3) / np.tanh(2)])
context, weights = additive_attention(query, keys, W_q, W_k, v)
print(weights, context)
```

```text output
[0.75 0.25] [2.5 2. ]
```

### Rules

- `d_q`, `d_k` and `a` may all differ.
- Scores may be large, when `v` is. Nothing overflows.
- No loop over the keys. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: shapes first</summary>

What are the shapes of `query @ W_q` and of `keys @ W_k`? What does NumPy do when you add them?

</details>

<details>
<summary>Hint 2: from the hidden layer to a score</summary>

After the $\tanh$ you have an array `(T, a)`, a row for each key. You want one number for each row, the dot product with `v`.

</details>

<details>
<summary>Hint 3: the last two steps</summary>

They are the same as in every attention: a [softmax](seq-attention-softmax-last-axis) that does not overflow, and a weighted mean of the rows of `keys`.

</details>

## Explanation

The query becomes a vector `(a,)` and the keys become `(T, a)`. Adding them puts the same query beside every key, so no loop is needed. The product with `v` leaves one score for each key.

Compared with the dot product, this score has parameters of its own and can compare vectors of different lengths. It needs the hidden layer for every pair of a query and a key, though, while dot products of all pairs are one matrix product. That is why transformers use the dot product. In the paper on them, both work about equally well for short vectors, and for long ones the dot product needs the [square root](seq-attention-scaled-dot-product).

The scores are bounded: $\tanh$ lies between -1 and 1, so $|s_j|$ is at most $\sum_i |v_i|$. How sharp the weights can get is up to the length of `v`, and that is learned.

`keys @ W_k` does not depend on the query. When a translation is written, it is computed once for the sentence and used again for each word.

## Afterwards

<details>
<summary>How does additive attention score a query and a key?</summary>

With a small network: both are brought to the same length and added, $\tanh$ is applied, and a learned vector turns the result into one number.

</details>

<details>
<summary>What can an additive score do that a dot product cannot?</summary>

Compare vectors of different lengths, since each has a matrix of its own. The dot product needs equal lengths.

</details>

<details>
<summary>Why do transformers use the dot product all the same?</summary>

All pairs of queries and keys are a single matrix product. The additive score needs a hidden layer for every pair.

</details>
