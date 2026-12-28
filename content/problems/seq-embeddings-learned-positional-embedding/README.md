---
name: seq-embeddings-learned-positional-embedding
title: A vector for each place, and then an end
tags: [transformers, embeddings, gradients]
difficulty: Intermediate
---

## Statement

[Attention](seq-attention-scaled-dot-product) sees a set of words and not their order. So GPT-2 has, beside a vector for each word, a vector for each *place*: a table with 1,024 rows, one for the first word of a text, one for the second and so on. The vector of the place is added to that of the word. The table is learned, like all other weights.

That is as plain as it can be, and it has two consequences. There is no row for word 1,025. And a row learns only from texts that are long enough to reach it.

- `place_vectors(table, start, length)` returns the rows for `length` places from `start` on, $(\text{length}, d)$. While a model [writes with a cache](inf-kv-autoregressive-cache), it sees only the new word, and `start` is the number of words before it. If a place lies beyond the end of the table, raise a `ValueError`.
- `table_gradient(grad, lengths, places)` returns the gradient for a table with `places` rows, $(\text{places}, d)$. `grad` is $(B, T, d)$: the derivative of the loss with respect to the vector that word $t$ of text $b$ got from the table. Text $b$ has `lengths[b]` words. What stands behind its end in `grad` does not count.

### Example

Four texts of different lengths. The first place learns from all of them, the fourth only from one, and the last two rows from none.

```python
table = np.arange(12.0).reshape(6, 2)
print(place_vectors(table, start=3, length=2))
grad = np.ones((4, 4, 2))
print(table_gradient(grad, lengths=[1, 4, 2, 2], places=6)[:, 0])
```

```text output
[[6. 7.]
 [8. 9.]]
[4. 3. 1. 1. 0. 0.]
```

### Rules

- $T$ is at most `places`, and each length lies between 0 and $T$.
- `length` can be 0. Then the result has the shape $(0, d)$, as long as `start` is at most the number of rows.
- `grad` is not changed, and what stands behind the end of a text can also be `nan`.

### Hints

<details>
<summary>Hint 1: a slice says nothing</summary>

`table[1000:1030]` with 1,024 rows returns 24 rows without a word. Which comparison finds this before the slice is taken?

</details>

<details>
<summary>Hint 2: the same row in many texts</summary>

Place $t$ has one row in the table, and every text used it. When something is used several times, what happens to its gradients?

</details>

<details>
<summary>Hint 3: filler that is not a number</summary>

`nan * 0` is `nan`. So replace what stands behind the ends, with a mask of the shape $(B, T, 1)$ and `np.where`.

</details>

## Theory

### Some rows learn little

If most texts of the training have 200 words, the rows from 500 on hardly ever get a gradient. They stay close to the random numbers with which they began. The model has the rows, and it is lost when it needs them. So one trains with texts of the full length, [packed](txf-llmeng-sequence-packing) from several if need be.

### No row, no answer

A model with 1,024 rows cannot read a longer text. Not worse: not at all. One can [stretch](vision-vit-cls-position-embedding) the table, which works for pictures and badly for texts, or train again.

Methods that compute the place from a formula have no such edge. [Rotated positions](seq-embeddings-rope) also put the *distance* of two words into the comparison, and not their places. That is what most models use today.

## Explanation

The check of the end is the important line. Without it, the slice is shorter than the text, and the addition to the word vectors fails with a message about shapes, or, if a single row is left, it is broadcast to all words without any message.

`start` is where the mistake with caches is made: a program that always takes the rows from 0 gives every new word the first place. The text gets worse from the second word on, and nothing fails.

For the gradient, `np.add.at` would do as well, with the place as the index. Since all texts use the places in the same order, a sum over the first axis is enough.

## Afterwards

<details>
<summary>What are the limits of a learned table of positions?</summary>

It has no row for places beyond its end, so longer texts cannot be read. And rows that few texts reach are hardly trained.

</details>

<details>
<summary>Which position does a new word get when a model writes with a cache?</summary>

The number of words before it, prompt included. Starting at 0 again is a common mistake that causes no error.

</details>
