---
name: problem-170-sequence-padding
title: "Texts of different length in one array"
tags: [transformers, batching, masks]
difficulty: Beginner
---

## Statement

An array needs rows of equal length, and texts are not equally long. So the shorter ones are filled up with a filler token, and a mask says which places are real. While a model is trained, the filler goes to the right. When it writes, the filler goes to the left: the next word is appended at the end of every row, and there must be a real word there.

```text
right                left
 12  7  5            12  7  5
 31  .  .             .  .  31
  8  9  .             .  8   9
```

- `pad_batch(sequences, pad_value=0, side="right")` takes a list of lists of token ids. It returns `(padded, lengths)`: an integer array `(B, T)`, where `T` is the length of the longest text, and the lengths `(B,)`.
- `real_mask(lengths, width, side="right")` returns a boolean array `(B, width)`, `True` where a real token stands.
- `positions(lengths, width, side="right")` returns the place of each token in its own text, `(B, width)`, counted from 0. Places with filler have 0. The model needs it for the position embeddings.

### Example

Filled on the left, the last column holds the last word of every text. The position of a word is still counted from the start of its own text.

```python
batch = [[12, 7, 5], [31], [8, 9]]
padded, lengths = pad_batch(batch, side="left")
print(padded, lengths)
print(real_mask(lengths, 3, side="left").astype(int))
print(positions(lengths, 3, side="left"))
```

```text output
[[12  7  5]
 [ 0  0 31]
 [ 0  8  9]] [3 1 2]
[[1 1 1]
 [0 0 1]
 [0 1 1]]
[[0 1 2]
 [0 0 0]
 [0 0 1]]
```

### Rules

- The filler can be a token that also appears in the texts, so the mask comes from the lengths and never from comparing with the filler.
- `real_mask` and `positions` need no loop.
- A text can be empty. A batch without any texts gives an array of shape `(0, 0)`.

### Hints

<details>
<summary>Hint 1: start with filler</summary>

What does the array look like before any text is in it? Which part of row `i` does text `i` take?

</details>

<details>
<summary>Hint 2: one comparison for all rows</summary>

On the right side, a place is real if its column number is smaller than the length of its row. Which shapes make this one comparison for the whole array?

</details>

<details>
<summary>Hint 3: the first real column</summary>

On the left side, real tokens start at column `width - length`. What does a column number have to be reduced by, so that it becomes a position?

</details>

## Explanation

`np.arange(width) < lengths[:, None]` compares `(width,)` with `(B, 1)`, and broadcasting makes it `(B, width)`. For the left side, the columns are counted from the first real one. The same number is the position, so `positions` and `real_mask` have the same core.

The rule about the mask is there for a reason. Many models have no filler token of their own and use the end-of-text token instead. If the mask is computed as `ids != pad_id`, a real end of text is masked too, and the model never learns to stop.

Two mistakes show up only in the output. With filler on the right during generation, the model continues after filler, and shorter prompts give nonsense. With filler on the left and positions counted from column 0, every word gets a wrong position, and the answers get a little worse without any error.

`transformers` has `tokenizer.pad` with `padding_side`, and computes the positions as the running sum of the mask minus 1. In PyTorch, `torch.nn.utils.rnn.pad_sequence` does the first part.

## Afterwards

<details>
<summary>On which side is the filler during training, and on which while writing?</summary>

Training: right. Writing: left, so that every row ends with a real word and the next one can be appended.

</details>

<details>
<summary>Why should a mask not be computed as ids != pad_id?</summary>

The filler is often a real token as well, such as the end of text. It would be masked where it means something.

</details>
