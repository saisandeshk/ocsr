---
name: lm-cross-attention
title: "Cross-attention: ask one text, read another"
tags: [transformers, attention, translation]
difficulty: Intermediate
---

## Statement

A model that translates reads one text and writes another. While it writes, each new position has to look something up in the text that was read. This is attention with two sources: the **queries** come from the text that is being written, the **keys and values** from the one that was read. The same step lets a model that draws pictures look at the words of its prompt.

Write `cross_attention(x_dec, enc, W_q, W_k, W_v, enc_mask)`:

$$Q = X_{\text{dec}} W_q \qquad K = E\, W_k \qquad V = E\, W_v$$

followed by [attention](seq-attention-scaled-dot-product), which is there for you.

| array | shape | |
|---|---|---|
| `x_dec` | `(T_dec, d_dec)` | the text being written |
| `enc` | `(T_enc, d_enc)` | the text that was read |
| `W_q` | `(d_dec, d_k)` | |
| `W_k`, `W_v` | `(d_enc, d_k)`, `(d_enc, d_v)` | |
| `enc_mask` | `(T_enc,)` | 1 for a real word, 0 for padding |

It returns `(output, weights)`, `(T_dec, d_v)` and `(T_dec, T_enc)`.

### Example

Two positions ask three words, the last of which is padding. The first position looks for the first word and the second for the second, and nobody looks at the third.

```python
eye = np.eye(2)
x_dec = np.array([[4.0, 0.0], [0.0, 4.0]])
enc = np.array([[1.0, 0.0], [0.0, 1.0], [9.0, 9.0]])
values, real = np.array([[10.0], [20.0]]), np.array([1, 1, 0])
output, weights = cross_attention(x_dec, enc, eye, eye, values, real)
print(weights.round(3))
print(output.round(2))
```

```text output
[[0.944 0.056 0.   ]
 [0.056 0.944 0.   ]]
[[10.56]
 [19.44]]
```

### Rules

- `T_dec` and `T_enc` may differ, and so may `d_dec` and `d_enc`.
- Padding gets a weight of 0, and what stands there has no influence on the result.
- `enc_mask` may hold numbers or booleans. At least one word is real.
- Every position may look at every real word. There is no future to hide in a text that has been read.

### Hints

<details>
<summary>Hint 1: who has as many rows</summary>

The result has a row for each position that is being written. Which of the three, `Q`, `K` and `V`, has that many rows?

</details>

<details>
<summary>Hint 2: from 1 and 0 to a mask for the scores</summary>

Attention adds its mask to the scores. Which number does it need where `enc_mask` is 1, and which where it is 0? `np.where` chooses between two.

</details>

<details>
<summary>Hint 3: the shape of the mask</summary>

The scores are `(T_dec, T_enc)`, and the mask is `(T_enc,)`. Along which axis does it broadcast? Is that the right one?

</details>

## Explanation

The only new thing is where the arrays come from. As the number of rows of `Q` decides about the output, there is a result for each position that is written, whatever the length of the other text. In the weights, a row says which words of the source this position has looked at. For a translation you can read off which word was translated by which.

The mask `(T_enc,)` broadcasts along the rows, so the same words are hidden from every query. A causal mask would be wrong here: the source is finished, and its last word may be needed for the first word of the translation. The causal mask belongs to the other attention of the block, in which the written text looks at itself.

Keys and values depend only on the source. A model that writes word by word computes them once and uses them for every new word.

In the paper on the transformer, every block of the writing half has three parts: causal self-attention, cross-attention, and the feed-forward layer. Models such as GPT have no second text and leave the cross-attention out.

## Afterwards

<details>
<summary>In cross-attention, what comes from which text?</summary>

The queries come from the text that is being written, the keys and values from the text that was read. The result has a row for each query.

</details>

<details>
<summary>Why does cross-attention need no causal mask?</summary>

The text that was read is complete, so there is no future in it. Only its padding has to be hidden.

</details>

<details>
<summary>What does a model compute only once when it writes a translation word by word?</summary>

The keys and values of the source. They do not depend on what has been written.

</details>
