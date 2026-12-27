---
name: lm-sft-loss-mask
title: "Learn the answer, not the question"
tags: [fine-tuning, llm, masking, loss]
difficulty: Intermediate
---

## Statement

After its pretraining, a model can continue a text, but it does not answer. It learns that from pairs of a question and an answer. Both stand in one sequence, and the model reads both, but only the words of the answer count in the loss. It should not learn to write questions.

A batch holds texts of different length, filled up at the end:

```text
position     0  1  2  3  4  5  6
row 0        q  q  q  a  a  a  .       prompt_len 3, seq_len 6
row 1        q  a  a  .  .  .  .       prompt_len 1, seq_len 3
```

**The mask.** `response_mask(prompt_lens, seq_lens, T)` returns a boolean array `(B, T)`: `True` for the words of the answers. `seq_lens` counts question and answer together.

**The loss.** `sft_loss(logits, token_ids, prompt_lens, seq_lens)` returns the mean cross entropy over all answer words of the batch, as a `float`. `logits` is `(B, T, V)`: the scores at position `t` are the prediction for the word at position `t + 1`. `token_ids` is `(B, T)`.

### Example

Three words, and the model is sure at each position that word 1 comes next. The text is 0, 0, 1, 1. With a question of 2 words, both answer words are what it expects. With a question of 1 word, the 0 in the second place belongs to the answer too.

```python
print(response_mask([3, 1], [6, 3], 7).astype(int))
logits = np.zeros((1, 4, 3))
logits[:, :, 1] = 5.0
ids = np.array([[0, 0, 1, 1]])
print(round(sft_loss(logits, ids, [2], [4]), 3))
print(round(sft_loss(logits, ids, [1], [4]), 3))
```

```text output
[[0 0 0 1 1 1 0]
 [0 1 1 0 0 0 0]]
0.013
1.68
```

### Rules

- The first word of an answer counts. It is predicted from the last word of the question.
- The mean is taken over all answer words, not over the rows: a long answer weighs more than a short one.
- Scores can be in the thousands. Nothing overflows.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two borders for each row</summary>

A position belongs to the answer if it lies between two numbers, and these differ from row to row. Which shape do they need, so that all positions are compared with them at once?

</details>

<details>
<summary>Hint 2: who predicts whom</summary>

`T` positions give `T - 1` predictions that can be checked. Which positions do the scores come from, and which the right words? To which of the two does the mask belong?

</details>

<details>
<summary>Hint 3: what to divide by</summary>

After the mask, most terms are 0. If you call `mean` now, by which number do you divide, and by which one should it be?

</details>

## Explanation

The mask says which words are to be learned, so it belongs to the targets. It is cut like the targets, `[:, 1:]`, and not like the scores. If you cut it like the scores, you lose the first word of each answer, and the model learns to predict the first filler word instead. Nothing crashes and the loss still falls, so the mistake is hard to find.

The question still matters. It goes through the model, and the answer words look back at it. Only its own predictions are left out of the loss.

In PyTorch, one writes -100 into the targets wherever nothing should be learned. `F.cross_entropy` leaves these places out, also in the denominator. The shift by one happens within the model in many libraries: there, labels and inputs are the same sequence.

## Afterwards

<details>
<summary>In supervised fine-tuning, which words are in the loss, and which does the model read?</summary>

It reads the question and the answer. Only the words of the answer are in the loss.

</details>

<details>
<summary>Is the first word of the answer learned, and from which position is it predicted?</summary>

Yes, from the last word of the question. So the mask belongs to the targets, not to the scores.

</details>
