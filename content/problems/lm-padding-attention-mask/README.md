---
name: lm-padding-attention-mask
title: Some answers end earlier
tags: [inference, decoding, batching]
difficulty: Intermediate
---

## Statement

A model can answer eight questions in nearly the same time as one, if they go through it together. But the questions are not equally long, and neither are the answers. So the batch needs some bookkeeping. The questions are [filled up on the left](problem-170-sequence-padding), so that all of them end in the same column and the next token can be written behind it. An answer that has ended has to wait until the others are done, without anything getting into it.

The model is a function: `next_token(ids, mask)` takes the token ids $(B, T)$ and a boolean mask $(B, T)$ that is `True` where a real token stands. It returns the next token for each row, $(B,)$.

Write `generate(next_token, prompts, end, longest, pad)`.

- `prompts` is a list of $B$ lists of token ids. Fill them up on the left with `pad` to the length of the longest one.
- Ask the model again and again. The new tokens go to the end of each row, and the mask grows along.
- The token `end` ends an answer. From then on, the row gets `pad` with the mask `False`, whatever the model says about it.
- Stop as soon as all answers have ended, or after `longest` new tokens.
- Return a list with the answers, each as a list of token ids, without the prompt, without `pad` and without `end`.

### Example

A model that counts on from the last token and ends at 9. The batch as the model gets it, at its first and its third call:

```python
def count_on(ids, mask):
    if ids.shape[1] in (3, 5):
        print(ids, mask.astype(int), sep="\n")
    return ids[:, -1] + 1

print(generate(count_on, [[4], [1, 2, 3], [6, 7]], end=9, longest=4, pad=0))
```

```text output
[[0 0 4]
 [1 2 3]
 [0 6 7]]
[[0 0 1]
 [1 1 1]
 [0 1 1]]
[[0 0 4 5 6]
 [1 2 3 4 5]
 [0 6 7 8 0]]
[[0 0 1 1 1]
 [1 1 1 1 1]
 [0 1 1 1 0]]
[[5, 6, 7, 8], [4, 5, 6, 7], [8]]
```

### Rules

- Every prompt has at least one token.
- `pad` can also occur as a real token in a prompt or an answer. Only the mask says what is real.
- If all answers have ended, the model is not called again.
- The prompts are not changed.

### Hints

<details>
<summary>Hint 1: two arrays that grow</summary>

Keep the ids and the mask as arrays, and hang on a new column in each round. Which value does the mask get for a row that has ended?

</details>

<details>
<summary>Hint 2: who is still writing</summary>

An array `running` with one truth value for each row is enough. After each round, a row goes on running if it was running and its new token is not `end`.

</details>

<details>
<summary>Hint 3: collecting the answers</summary>

The new columns together with their mask contain all answers. Or you append to a list for each row while it runs.

</details>

## Theory

### Why on the left

The model writes behind the last column. If short questions were filled up on the right, their last column would be filler, and the model would be asked what comes after nothing. With the filler on the left, all questions end in the same place.

The filler is still in the row, and attention must not see it. That is what the mask is for. The positions have to be counted without it too, or the first word of a short question would be word number 200. Most libraries compute them from the mask: the running count of real tokens, minus one.

### What waiting costs

If seven answers have 20 tokens and one has 500, the whole batch takes 500 rounds, and most of the work is done for rows that ended long ago. That is why programs that serve many people replace a finished row [right away](inf-batch-continuous-batching) by the next question.

## Explanation

What the model says for a finished row is thrown away. It must be thrown away: with only its mask set to `False`, the row would still get new tokens, and one of them could be `end` again or anything else.

The mask of the new column has to be right *before* the next call. A row that ends in this round has a real last token, namely `end`. Here it does not matter what stands there, because nobody looks at this row any more.

In `transformers`, this is what `generate` does with `attention_mask`, `eos_token_id` and `pad_token_id`. The warning "decoder-only architecture is being used, but right-padding was detected" is about the side on which the filler stands.

## Afterwards

<details>
<summary>Why are prompts filled up on the left when a batch of answers is generated?</summary>

New tokens are written behind the last column. All prompts have to end there, or the model would continue filler.

</details>

<details>
<summary>What happens to an answer that has ended while others of its batch go on?</summary>

Its row gets filler with the mask off, and what the model says for it is thrown away. The work for it is done all the same.

</details>
