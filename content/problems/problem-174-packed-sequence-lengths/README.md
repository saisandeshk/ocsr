---
name: problem-174-packed-sequence-lengths
title: "Packing: many texts in one row, without filler"
tags: [transformers, batching, masks, attention]
difficulty: Intermediate
---

## Statement

When texts of very different length are [filled up](problem-170-sequence-padding) to one width, half of a batch can be filler, and the GPU computes it for nothing. Packing puts the texts one behind the other into one row. Then two things have to be repaired. Each text must count its positions from 0 again, and no word may look into another text.

```text
lengths 3, 1, 2

text        0  0  0  1  2  2
position    0  1  2  0  0  1

may look    x
            x  x
            x  x  x
                     x
                        x
                        x  x
```

All functions take the lengths of the texts in the row, `(n,)`, with the sum `T`.

- `row_offsets(lengths)` returns where each text starts, `(n,)`.
- `packed_positions(lengths)` returns the position of every token in its own text, `(T,)`.
- `packed_mask(lengths)` returns a boolean array `(T, T)`. Entry `(i, j)` is `True` if token `i` may look at token `j`: both are in the same text, and `j` does not come after `i`.

### Example

The row from the drawing. The mask falls apart into one triangle for each text, and row 3 sees nothing of the text before it.

```python
lengths = np.array([3, 1, 2])
print(row_offsets(lengths))
print(packed_positions(lengths))
print(packed_mask(lengths).astype(int))
```

```text output
[0 3 4]
[0 1 2 0 0 1]
[[1 0 0 0 0 0]
 [1 1 0 0 0 0]
 [1 1 1 0 0 0]
 [0 0 0 1 0 0]
 [0 0 0 0 1 0]
 [0 0 0 0 1 1]]
```

### Rules

- No loops. `np.repeat` can take a different number for each element.
- A length can be 0. Such a text takes no place, and those after it are not disturbed.
- A negative length is a `ValueError` in `row_offsets`.
- `lengths` stays as it was.

### Hints

<details>
<summary>Hint 1: where a text starts</summary>

A text starts where all texts before it end. Which running sum is that, and does it contain the text itself?

</details>

<details>
<summary>Hint 2: one number per token</summary>

You have one offset per text and need one per token. What must be subtracted from the places 0 to `T - 1`, so that each text starts at 0?

</details>

<details>
<summary>Hint 3: two conditions</summary>

Give every token the number of its text. Comparing this array with itself, once as a column and once as a row, tells you which pairs belong together. What is the second condition?

</details>

## Explanation

Everything follows from `np.repeat(values, lengths)`, which spreads one value per text over all its tokens. With the offsets it gives the positions, and with the numbers 0, 1, 2 it says to which text each token belongs. A text of length 0 is repeated 0 times and disappears by itself. The other way to number the tokens, a 1 at every start and then a running sum, needs more care: an empty text at the end starts behind the last token.

The mask consists of triangles along the diagonal. If it is forgotten, nothing crashes: the model trains, and the first words of each text are predicted from a text that has nothing to do with them. Many training codes leave it out on purpose for pretraining, with an end-of-text token between the texts, because the harm is small and the fast attention kernels want a plain causal mask. For fine-tuning on short answers it matters more.

One detail belongs to the loss: the last word of a text must not be trained to predict the first word of the next one. That target gets a [label that is ignored](lm-sft-loss-mask).

The mask has $T^2$ entries. In practice one passes on the positions or the lengths instead, and FlashAttention computes each text by itself. In `transformers` this is done by the `DataCollatorWithFlattening`.

## Afterwards

<details>
<summary>What has to be changed when several texts share one row?</summary>

Positions start at 0 for every text, words look only at their own text, and the last word of a text has no target.

</details>

<details>
<summary>How do you get the position of each token from the lengths alone?</summary>

The place in the row minus the offset of its text, and the offsets are spread over the tokens with `np.repeat(offsets, lengths)`.

</details>
