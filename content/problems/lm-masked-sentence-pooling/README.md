---
name: lm-masked-sentence-pooling
title: "One vector for a whole sentence"
tags: [transformers, embeddings, padding]
difficulty: Intermediate
---

## Statement

A transformer gives you a vector for every token. To search among sentences or to classify them, you need one vector for each sentence. There are several ways to get it, and they share a difficulty: the sentences of a batch have different lengths, the short ones are filled up with padding, and whatever stands at those places must not reach the result.

Write `pool_sentence(hidden, mask, mode)`. `hidden` has the shape `(B, T, d)`. `mask` has the shape `(B, T)`, with 1 for a real token and 0 for padding. The result is `(B, d)`:

| `mode` | the vector of a sentence |
|---|---|
| `"cls"` | the vector of its first token |
| `"mean"` | the mean over its real tokens |
| `"max"` | the largest number of its real tokens, for each of the `d` places |
| `"last"` | the vector of its last real token |

### Example

Two sentences, with two tokens and with three. The 99 at the end of the first one is padding, and no row of the results has a trace of it.

```python
hidden = np.array([[[1.0, -4.0], [3.0, -2.0], [99.0, 99.0]],
                   [[5.0, 0.0], [7.0, 1.0], [0.0, 8.0]]])
mask = np.array([[1, 1, 0], [1, 1, 1]])
for mode in ("cls", "mean", "max", "last"):
    print(mode, pool_sentence(hidden, mask, mode).tolist())
```

```text output
cls [[1.0, -4.0], [5.0, 0.0]]
mean [[2.0, -3.0], [4.0, 3.0]]
max [[3.0, -2.0], [7.0, 8.0]]
last [[3.0, -2.0], [0.0, 8.0]]
```

### Rules

- Every sentence has one real token or more, and its padding comes after them.
- The padding can hold anything, `nan` too. The result must not change with it.
- Any other `mode` raises a `ValueError`.
- No loop. `hidden` and `mask` stay as they were.

### Hints

<details>
<summary>Hint 1: a mask for vectors</summary>

`mask` has two axes and `hidden` has three. What shape must the mask have, so that it broadcasts over the `d` numbers of each token?

</details>

<details>
<summary>Hint 2: a value that does not matter</summary>

For the sum, put 0 where there is padding: it adds nothing. Is 0 right for the maximum too, when all real numbers of a sentence are negative? Which value never wins a maximum? And why is multiplying by the mask not enough when the padding holds `nan`?

</details>

<details>
<summary>Hint 3: a different place in each row</summary>

If a sentence has 2 real tokens, its last one stands at position 1. The mask tells you the number for each sentence. Then you need one position from each row: an index with two arrays, as in `a[rows, columns]`.

</details>

## Explanation

Each way has its own neutral value. For a sum it is 0, for a maximum it is $-\infty$. `np.where` puts it in place of the padding, so what stood there is gone. Multiplying by the mask looks the same for the sum, but $0 \cdot \text{nan}$ is `nan`, and padding can really hold that: a position that may look at nothing gets a softmax over $-\infty$ alone.

The mean divides by the number of real tokens of each sentence, `(B, 1)`, not by `T`. Dividing by `T` makes the vector of a sentence shorter the longer its neighbors in the batch are. The same sentence then has two vectors on two days, and nothing reports it.

Which way is right depends on how the model was trained. BERT has a special first token for it. Sentence-BERT found the mean to work better for comparing sentences. A model that reads from left to right can use only the last token, since no earlier one has seen the whole sentence. That is why you will see code for such models that pads on the left: then `hidden[:, -1]` is the last token of every row.

### Complexity

- Time: $O(B \cdot T \cdot d)$ for the mean and the maximum, $O(B \cdot (T + d))$ for the last token.

## Afterwards

<details>
<summary>Why do you put $-\infty$ and not 0 in the place of padding before a maximum?</summary>

If all real numbers are negative, 0 would win, and the padding would decide the result.

</details>

<details>
<summary>A mean divides by the length of the batch instead of the number of real tokens. What goes wrong?</summary>

The vector of a sentence gets smaller the more padding it has, so it depends on the other sentences of its batch.

</details>

<details>
<summary>Why does a model that reads from left to right pool with the last token?</summary>

It is the only one that has seen all the others.

</details>
