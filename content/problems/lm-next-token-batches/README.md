---
name: lm-next-token-batches
title: A text asks its own questions
tags: [language-models, data]
difficulty: Beginner
---

## Statement

Nobody has to label anything for a language model. A text brings its questions and answers along: after the first token, what is the second? After the first two, what is the third? A window of $T$ tokens asks $T$ such questions at once, and the answers are the same window moved by one.

```text
text    5  8  2  9  4  7
input   5  8  2  9
target     8  2  9  4
```

Write `make_lm_windows(token_ids, block_size, stride)`. `token_ids` is a long array of whole numbers, all texts behind each other. The windows have `block_size` tokens. The first begins at 0, the next one `stride` tokens later, and so on, as long as a whole window and the token behind it fit. The function returns the tuple `(X, Y)`, two arrays of the shape `(windows, block_size)`, with the inputs and the targets.

### Example

```python
X, Y = make_lm_windows(np.array([5, 8, 2, 9, 4, 7, 1, 3]), block_size=3, stride=2)
print(X)
print(Y)
```

```text output
[[5 8 2]
 [2 9 4]
 [4 7 1]]
[[8 2 9]
 [9 4 7]
 [7 1 3]]
```

### Rules

- The last target of a window has to exist. A window that would need one token more than there is is left out.
- If not a single window fits, both arrays have the shape `(0, block_size)`.
- The type of the numbers is that of `token_ids`, which is not changed.

### Hints

<details>
<summary>Hint 1: which starts are allowed?</summary>

A window that starts at $s$ reads the tokens from $s$ to $s + T$, the last one as a target. What is the largest $s$ for which that is still in the text?

</details>

<details>
<summary>Hint 2: all windows at once</summary>

If you have the starts as a column, and 0 to $T - 1$ as a row, their sum is a table of all places. An array can be read with a table of places.

</details>

## Theory

### One window, many examples

A window of 1,024 tokens is not one example but 1,024. At its first place the model sees one token, at its last all of them. The mask in the attention keeps each place from looking at the answers that stand to its right in the same window. So one pass through the network answers all questions, and this is a large part of the reason why such models can be trained at all.

### What the stride does

With `stride == block_size` every token is a target once. With a smaller one the windows overlap, and the text is seen several times, each time with another beginning. At the beginning of a window the model has little to go by, and an overlap gives these tokens more context the next time. For large texts nobody does that. There is always more text.

## Explanation

The starts are `np.arange(0, len(ids) - block_size, stride)`. For $n$ tokens the last allowed start is $n - T - 1$, and `arange` leaves out its end. If the text is too short, the end is 0 or below, there are no starts, and the shapes follow by themselves.

`Y` is `ids[places + 1]`. If you make `Y` from `X` by moving it, the last target of each window is missing, because it is not in `X`.

Texts that have nothing to do with each other stand side by side in the long array. Between them goes a mark for the end of a text, so that the model learns that nothing before it matters any more.

Real programs do not cut everything beforehand. They draw random starts for each batch, from a file with billions of tokens that is mapped into memory.

## Afterwards

<details>
<summary>Where do the targets of a language model come from?</summary>

From the text itself: they are the input moved by one token.

</details>

<details>
<summary>How many training examples are in one window of 1,024 tokens?</summary>

1,024: at every place the model predicts the next token from all before it.

</details>
