---
name: txf-llmeng-sequence-packing
title: Short texts, end to end
tags: [language-models, data]
difficulty: Intermediate
---

## Statement

A model reads rows of 2,048 tokens, and most texts have a few hundred. One text per row would leave three quarters of the table empty, and the empty places cost as much as the full ones. So one *packs* several texts into a row, one behind the other. The model must not notice: no text may look into another one, and each begins at position 0.

Write three functions.

- `pack(texts, length, pad=0)`: go through the texts in their order, and put each one whole into the first row that still has room for it. If no row has, begin a new one. Return the pair `(tokens, owner)`, both $(R, \text{length})$: the tokens, filled up with `pad`, and for each place the number of the text it belongs to, or $-1$ for padding.
- `positions(owner)`: for each token its place inside of its own text, counted from 0, and 0 for padding.
- `visible(owner)`: a boolean array $(R, \text{length}, \text{length})$. Entry $(r, i, j)$ says whether the token at place $i$ may look at the one at place $j$: only if both belong to the same text and $j \le i$. Padding looks at nothing and is not looked at.

### Example

```python
texts = [[5, 6, 7], [8, 9, 1, 2], [3, 4], [5]]
tokens, owner = pack(texts, length=6)
print(tokens)
print(owner)
print(positions(owner)[0], visible(owner)[0].astype(int), sep="\n")
```

```text output
[[5 6 7 3 4 5]
 [8 9 1 2 0 0]]
[[ 0  0  0  2  2  3]
 [ 1  1  1  1 -1 -1]]
[0 1 2 0 1 0]
[[1 0 0 0 0 0]
 [1 1 0 0 0 0]
 [1 1 1 0 0 0]
 [0 0 0 1 0 0]
 [0 0 0 1 1 0]
 [0 0 0 0 0 1]]
```

### Rules

- A text that is longer than `length` is cut off at `length`. No text is empty.
- A row holds its texts in the order in which they came in, without gaps. All padding is at its end.
- The arrays `tokens` and `owner` hold integers.

### Hints

<details>
<summary>Hint 1: what to remember of a row</summary>

While packing, a row is a list of tokens and a list of owners. The room that is left is the length minus the length of the list.

</details>

<details>
<summary>Hint 2: positions without a loop over the tokens</summary>

A text starts where the owner differs from that of the place before it. If you know for each place where its text started, the position is a subtraction.

</details>

<details>
<summary>Hint 3: all pairs at once</summary>

`owner[:, :, None] == owner[:, None, :]` compares every place with every other one of the same row.

</details>

## Theory

### What packing saves

The work of a model grows with the number of places, filled or not. For texts with 300 tokens in rows of 2,048, one text per row uses 15 % of the work. Packed, it is well over 90 %. For a training that costs a million, that is no detail.

The rule "first row with room" is called *first fit*. It never needs more than about 1.7 times the smallest possible number of rows, and for many short texts it comes very close to it.

### Why the mask is needed

Without it, the third text of a row could look at the first two. For a training on web pages, many teams leave it like that and only put a separator in between: the model learns that what stands before the separator does not help. For questions and answers, it does harm, because the answer to one question would lean on another one.

## Explanation

The mask is the [causal mask](seq-attention-causal-mask) and "same text", joined with an "and". It looks like a row of triangles along the diagonal.

Fast implementations never build it. A row of 2,048 tokens would need four million entries. They pass on the *lengths* of the texts, and the attention kernel works on each piece by itself.

The loss has a border as well: the last token of a text must not be asked to predict the first token of the next one.

## Afterwards

<details>
<summary>Which two things have to be adapted when several texts share a row?</summary>

The attention mask, so that no text sees another one, and the positions, which begin at 0 for each text.

</details>

<details>
<summary>What does packing save compared to one text per row?</summary>

The padding. It takes as much work as real tokens, and with short texts it is most of the table.

</details>
