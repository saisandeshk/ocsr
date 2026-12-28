---
name: txf-lm-output-projection
title: Scores only where they are needed
tags: [transformers, llm, inference]
difficulty: Beginner
---

## Statement

A transformer ends with one vector per position. The last layer compares each of them with a row for every word of the vocabulary, and the dot products are the scores of the words, the logits.

In training, all positions are needed. When a model writes, only the last one is: it says which word comes next. For a prompt of 8,000 words and a vocabulary of 128,000, all scores together take 4 GB, and all but one row of them is thrown away. So the choice of the position has to come first, and the product second.

- `output_projection(hidden_states, output_weight)` returns the scores at all positions. `hidden_states` is `(..., d)`, `output_weight` is `(V, d)`, the result `(..., V)`.
- `last_token_logits(hidden_states, lengths, output_weight)` returns the scores for the next word of each text, `(B, V)`. `hidden_states` is `(B, T, d)`. The texts were filled up on the right to the same length, and `lengths`, `(B,)`, says how many real words each one has.

### Example

Two texts with 3 and with 1 word. The second one is asked at its only word, and not at the filler behind it, which holds the value 9.

```python
hidden = np.array([[[1.0, 0], [0, 1], [2, 1]], [[0, 5], [9, 9], [9, 9]]])
W = np.array([[1.0, 0], [0, 1], [1, 1], [-1, 0]])
print(output_projection(hidden, W).shape)
print(last_token_logits(hidden, np.array([3, 1]), W))
```

```text output
(2, 3, 4)
[[ 2.  1.  3. -2.]
 [ 0.  5.  5.  0.]]
```

### Rules

- `last_token_logits` never computes the scores of other positions. The tests measure the memory that it takes.
- No loop over the texts. Every text has at least one word.

### Hints

<details>
<summary>Hint 1: which matrix has to be turned</summary>

You have `d` numbers in a vector and `(V, d)` in the table. The inner sizes of `@` have to be the same.

</details>

<details>
<summary>Hint 2: another position in every row</summary>

`hidden_states[:, -1]` takes the same position from all texts. What do you put in place of `:`, so that row 0 goes with the first position, row 1 with the second, and so on?

</details>

## Explanation

`hidden_states[np.arange(B), lengths - 1]` walks along both index arrays together: text 0 at its last word, text 1 at its last word. With `hidden_states[:, lengths - 1]` one would get every combination, `(B, B, d)`, which goes unnoticed if there is a single text.

The order of the two steps decides over the memory. `output_projection(hidden_states, W)[np.arange(B), lengths - 1]` returns the same numbers and needs `B * T * V` of them on the way. This is a frequent reason why a server runs out of memory with long prompts, although the weights and the [cache](inf-kv-cache-size-estimation) fit.

The Transformers library has the argument `logits_to_keep` for this purpose. Servers fill up on the left or put texts [one behind the other](problem-174-packed-sequence-lengths), and then look up the last positions in the same way.

In training there is no way around the scores at all positions, but they need not be there at the same time. Many training programs compute the loss for a few thousand positions, add it up, and go on to the next ones.

## Afterwards

<details>
<summary>At how many positions does a model need its scores while it writes?</summary>

At one per text, the last real one. The scores of the others would be thrown away.

</details>

<details>
<summary>Why is the memory for all scores so large?</summary>

It has a number for every position and every word of the vocabulary, and the vocabulary has a hundred thousand words or more.

</details>
