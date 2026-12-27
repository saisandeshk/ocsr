---
name: rl-alignment-preference-datasets-chosen-rejected
title: "Two answers in one batch"
tags: [fine-tuning, preferences, datasets, llm]
difficulty: Intermediate
---

## Statement

People find it hard to write the perfect answer, but they can say which of two they like better. So data for this kind of training consists of a question and two answers, one chosen and one rejected. To learn from them, a model has to say how likely it finds each of the two. That takes one pass through the model for all of them, if you put them into one batch in the right way.

**A pair.** `build_preference_pair(prompt_ids, chosen_ids, rejected_ids)` returns a dictionary: `"prompt_len"`, and `"chosen"` and `"rejected"`, two arrays that each hold the question followed by the answer.

**A batch.** `collate_pairs(pairs, pad_id)` puts `N` such pairs into one array. The first `N` rows are the chosen ones, the next `N` the rejected ones, in the same order. Everything is filled up with `pad_id` at the end, to the length `T` of the longest. It returns `(input_ids, response_mask)`, both `(2 * N, T)`. The mask is `True` for the words of the answers.

```text
pair 0, chosen       q q q a a .
pair 1, chosen       q q a a a a
pair 0, rejected     q q q a . .
pair 1, rejected     q q a a . .
```

**The result.** `answer_logprobs(logits, input_ids, response_mask)` takes the scores of the model, `(2 * N, T, V)`, those at position `t` for the word at `t + 1`. It returns `(chosen, rejected)`, `(N,)` each: the logarithm of the probability of the whole answer, the sum over its words.

### Example

A question of two words, an answer of two and one of a single word. A model that finds all 4 words equally likely gives the answers the probabilities 1/16 and 1/4.

```python
pair = build_preference_pair([7, 8], [1, 2], [3])
ids, mask = collate_pairs([pair], pad_id=0)
print(ids)
print(mask.astype(int))
chosen, rejected = answer_logprobs(np.zeros((2, 4, 4)), ids % 4, mask)
print(np.exp(chosen), np.exp(rejected))
```

```text output
[[7 8 1 2]
 [7 8 3 0]]
[[0 0 1 1]
 [0 0 1 0]]
[0.0625] [0.25]
```

### Rules

- The filler can also be an ordinary word number. So you cannot find it in the finished array, only the lengths tell.
- The result is a sum and not a mean over the words.
- Every question has at least one word. Nothing overflows for large scores.
- `input_ids` holds integers, `response_mask` booleans. What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: one list of rows</summary>

If you first put all sequences into one list, in the order of the rows, chosen and rejected ones are filled up in the same way. What do you need besides the sequence to write the mask of a row?

</details>

<details>
<summary>Hint 2: the shift</summary>

The scores at position `t` predict the word at `t + 1`. Which rows and columns of scores, words and mask go together?

</details>

<details>
<summary>Hint 3: from words to answers</summary>

You have the logarithm of the probability for each word, `(2 * N, T - 1)`, and the mask. What do you do with the words that do not count, and how do you separate the two halves in the end?

</details>

## Explanation

Both answers go through the model in the same batch. That is quicker than two passes. The library `trl` does it in the same way and calls it the concatenated forward pass.

The mask is written while the rows are filled, when the lengths are still known. Later, a filler looks like any other word.

The logarithms are added, since the probability of an answer is the product over its words. So a long answer always has a smaller probability than a short one, and the two are not compared directly. [DPO](lm-dpo-loss) compares each with what another model gives for the same answer, and there the length cancels.

## Afterwards

<details>
<summary>What does an example in a preference data set consist of?</summary>

A question and two answers, a chosen and a rejected one. Both sequences begin with the same question.

</details>

<details>
<summary>How do you get the log-probability of an answer from the scores of a model?</summary>

Take the log-softmax at each position before a word of the answer, pick the entry of this word, and add up over the answer. The question is not counted.

</details>
