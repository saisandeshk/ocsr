---
name: rl-alignment-supervised-fine-tuning-response-loss-mask
title: Find where the answers begin
tags: [fine-tuning, tokenization, data]
difficulty: Intermediate
---

## Statement

A model that learns to answer should learn [only from the words of the assistant](rl-alignment-instruction-vs-pretraining-datasets). If you build the data yourself, you know which words these are. Often you do not: what comes in is one long row of token ids, a whole conversation with several turns, and the only signs are the marks between them. So the answers have to be found again.

An answer begins right after the ids of the *start mark*, a list of one or more ids that stand in a row, such as those for `<|assistant|>` and the new line behind it. It ends with the *end mark*, a single id. The end mark belongs to the answer, because the model has to learn when to stop.

- `answer_mask(ids, start, end)` returns a boolean array as long as `ids`, `True` for every token of an answer. An answer without an end mark was cut off, and goes on to the end of the ids. If the start mark is not in the ids at all, raise a `ValueError`.
- `labels(ids, start, end, ignore=-100)` returns the array of targets for the training: the token itself where the mask is `True`, and `ignore` elsewhere.

### Example

A conversation with two answers. The start mark consists of the ids 5 and 1, the end mark is 9.

```python
ids = [4, 1, 20, 21, 9, 5, 1, 30, 31, 9, 4, 1, 22, 9, 5, 1, 32, 9]
print(answer_mask(ids, start=[5, 1], end=9).astype(int))
print(labels(ids, start=[5, 1], end=9))
```

```text output
[0 0 0 0 0 0 0 1 1 1 0 0 0 0 0 0 1 1]
[-100 -100 -100 -100 -100 -100 -100   30   31    9 -100 -100 -100 -100
 -100 -100   32    9]
```

### Rules

- What stands inside of an answer is never the beginning of another one: after a start mark, the next thing that counts is the end mark.
- The start mark itself is not part of the answer.
- An answer can consist of the end mark alone. If the ids end right behind a start mark, there is an empty answer and no error.
- `ids` can be a list or an array and is not changed.

### Hints

<details>
<summary>Hint 1: two states</summary>

Go through the ids and remember whether you are in an answer. Outside, look for the start mark. Inside, look for the end mark. Where do you continue after each of them?

</details>

<details>
<summary>Hint 2: comparing several ids</summary>

A slice of the list as long as the mark can be compared with the mark in one step. For an array, turn it into a list first.

</details>

## Theory

### What happens without the check

Suppose that the marks in the data differ from those that you look for by a single space. Nothing is found, every label is ignored, and the loss is a mean over nothing, `nan`, or 0, depending on the program. In the second case the training runs through the night and changes nothing. That is why a missing mark must be an error.

### Why marks are searched as ids and not as text

One could search the text and compute afterwards which tokens it became. But a tokenizer may join a mark with what stands around it. `<|assistant|>` is often a token of its own, and then all is well. A mark like `### Answer:` is ordinary text. In the middle of a line it becomes other ids than at its beginning. So one takes the ids from a real example of the data, and not from the mark alone.

## Explanation

The mask marks the tokens *to be predicted*. In the training, the output at place $t$ is compared with the token at $t + 1$, and it is this token whose mask counts. Libraries shift the labels by themselves. If you shift them as well, everything is off by one, and the model learns to predict the token after the next one.

The end mark is a part of the answer that is often forgotten. A model that was never shown it goes on writing after its answer and invents the next question of the user.

The library `trl` has a collator for exactly this task. It writes a warning for an example without the mark and ignores all of its tokens. Read the warnings.

## Afterwards

<details>
<summary>Why should a program stop if it finds no start mark in a conversation?</summary>

Then no token would be learned, and nothing would show it: the training runs and changes nothing. Mostly, the mark in the data differs slightly from the one searched for.

</details>

<details>
<summary>Does the end mark belong to what a chat model learns?</summary>

Yes, that of its own answers. Otherwise it does not know when to stop, and goes on with an invented question.

</details>
