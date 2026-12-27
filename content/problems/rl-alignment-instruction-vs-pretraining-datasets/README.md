---
name: rl-alignment-instruction-vs-pretraining-datasets
title: "Which words of a chat are learned"
tags: [fine-tuning, llm, datasets]
difficulty: Beginner
---

## Statement

For pretraining, every word of a text is a lesson. For a chat model that is wrong: it should learn to write what the assistant says, and not what the user says. So an example consists of two things, the words and a mask that says which of them are learned. The end of an answer is a lesson too. A model that never learns to stop will talk on, and play the user as well.

All examples are dictionaries with two arrays of the same length: `"input_ids"`, whole numbers, and `"loss_mask"`, booleans.

- `build_pretraining_example(token_ids)`: every word is learned.
- `build_chat_example(turns, eos_token_id)`: `turns` is a list of pairs `(role, ids)`, the role `"user"`, `"system"` or `"assistant"`, the ids a list of word numbers. The turns follow one after the other. After each turn of the assistant comes the end sign `eos_token_id`. Learned are the words of the assistant and these end signs.
- `build_instruction_example(prompt_ids, response_ids, eos_token_id)`: the smallest chat, one question and one answer.
- `fraction_of_tokens_supervised(example)`: which part of the words is learned, a `float`.

### Example

A chat with two answers. The number 99 is the end sign. Both answers and both end signs are learned, and the questions are not.

```python
turns = [("user", [5, 6, 7]), ("assistant", [1, 2]),
         ("user", [8]), ("assistant", [3])]
chat = build_chat_example(turns, eos_token_id=99)
print(chat["input_ids"])
print(chat["loss_mask"].astype(int))
print(round(fraction_of_tokens_supervised(chat), 3))
```

```text output
[ 5  6  7  1  2 99  8  3 99]
[0 0 0 1 1 1 0 1 1]
0.556
```

### Rules

- `"input_ids"` holds integers and `"loss_mask"` booleans, for empty lists too.
- A role that is not one of the three raises a `ValueError`. A typing error in the data would otherwise be a lesson that is lost without notice.
- The lists that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: two lists that grow together</summary>

Go through the turns once. What do you append to the words, and what to the mask, so that both have the same length after each turn?

</details>

<details>
<summary>Hint 2: the end sign belongs to the answer</summary>

If the assistant speaks, the turn is one word longer than its list. How do you handle that before you append, so that the mask is right by itself?

</details>

<details>
<summary>Hint 3: one function for both</summary>

A question with an answer is a chat with two turns. Which list of turns is that?

</details>

## Explanation

The words of a turn are completed first, with the end sign if the assistant speaks. After that, both lists grow by the same length, so they cannot get out of step.

The end sign with `True` is the small thing on which everything depends. At the place after the last word of the answer, the model has to predict the end. If this place is not in the loss, nobody ever tells it to.

In a real format, more signs stand between the turns, for example a mark for who is speaking ([a chat template](lm-special-tokens-chat-template)). The marks in front of an answer are given to the model when it is used, so they are not learned either. Some templates in the library `transformers` can return exactly this mask, under the name `return_assistant_tokens_mask`.

The mask belongs to the words. The loss needs it shifted by one, together with the targets, because each word is predicted from the one before it. That is what [the loss](lm-sft-loss-mask) does.

## Afterwards

<details>
<summary>Which words of a chat are in the loss?</summary>

What the assistant says, and the end sign after each answer. Not the user's words, nor those of the system.

</details>

<details>
<summary>A fine-tuned model answers well and then goes on with a question of its own. What went wrong?</summary>

The end sign after the answers is probably missing in the examples, or it is masked out of the loss.

</details>
