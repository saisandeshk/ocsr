---
name: txf-lm-full-forward-pass
title: The whole model, and a test that it does not peek
tags: [transformers, llm, architecture]
difficulty: Intermediate
---

## Statement

All parts are there. Now they become a language model, from token numbers to scores for the next word:

```text
token_ids      (B, T)
   │  a row of the table for each word, plus its position
   ▼
x              (B, T, d)
   │  one block after another, with the mask
   ▼
x              (B, T, d)
   │  compared with every word
   ▼
logits         (B, T, V)
```

- `full_lm_forward(token_ids, token_embedding_table, blocks_params, num_heads, tied, output_weight=None, mask=None)` returns the logits. The table is `(V, d)`. `blocks_params` is a list with a dictionary for each block, as `stack_transformer_blocks` takes it, and can be empty. `tied` and `output_weight` are passed on to `compute_output_logits`.
- `sees_the_future(forward, token_ids, vocab_size)` tests a model. `forward` takes token numbers `(B, T)` and returns logits `(B, T, V)`. The result is `True` if a change of some word changes the logits at any position before it.

The second function finds the most expensive mistake that one can make here. Without a causal mask, each position sees the word that it should predict. The loss in training is wonderful, and the model cannot write a single sentence.

The five parts are there for you: `embedding_forward(ids, table)`, `sinusoidal_positional_encoding(T, d)`, `stack_transformer_blocks(x, num_heads, blocks_params, mask=None)`, `compute_output_logits(x, table, tied, output_weight)` and `init_blocks(rng, num_layers, d_model, d_ff)` for your own experiments.

### Example

The same model without and with a causal mask.

```python
rng = np.random.default_rng(0)
E, blocks = rng.normal(size=(10, 8)), init_blocks(rng, 2, 8, 16)
causal = np.triu(np.full((5, 5), -np.inf), k=1)
ids = np.array([[3, 1, 4, 1, 5]])
print(full_lm_forward(ids, E, blocks, num_heads=2, tied=True).shape)
for mask in (None, causal):
    model = lambda t: full_lm_forward(t, E, blocks, 2, True, mask=mask)
    print(sees_the_future(model, ids, vocab_size=10))
```

```text output
(1, 5, 10)
True
False
```

### Rules

- The positions are added once, before the first block.
- `sees_the_future` changes the words from the second on, one at a time, in all texts of the batch at once, and each time compares all positions before that word. Rounding errors do not count as a change: compare with `np.allclose`. It leaves `token_ids` as it was.

### Hints

<details>
<summary>Hint 1: shapes that fit</summary>

The vectors of the words are `(B, T, d)`, and those of the positions `(T, d)`. Do you have to do anything before adding them?

</details>

<details>
<summary>Hint 2: how to change a word</summary>

The new number has to be another one, and it has to be below `vocab_size`. How do you get that without a case distinction?

</details>

<details>
<summary>Hint 3: what may change and what may not</summary>

If you change word `t`, the logits at `t` and after it may change. Which slice has to stay the same?

</details>

## Explanation

The model itself is four calls. Each part keeps the shape `(B, T, d)`, and that is why they fit together in any number.

`sees_the_future` needs no knowledge of the inside. It asks the model a question that every causal model has to answer in the same way, and so it also finds leaks that nobody has thought of: a mask that is shifted by one, a mask that was lost in one of the blocks, a norm over all positions, a convolution that is centered. It is worth running such a test on every model that you build, before the first training step.

It is enough to run the model `T` times on a small text. The number of the changed word is one further, with the last wrapping around to 0, so it is always another word.

GPT-2 differs from this model in two things. It learns a table for the positions, and it has one more norm between the last block and the scores. Without that norm, [the size of the vectors](txf-modern-pre-norm-vs-post-norm) grows with every block and with it the scores.

## Afterwards

<details>
<summary>What are the steps from token numbers to logits?</summary>

A vector for each word plus its position, then the blocks with the causal mask, then the dot products with a row for each word of the vocabulary.

</details>

<details>
<summary>How do you find out from outside whether a model sees the future?</summary>

Change one word and compare the outputs before it. They have to stay the same.

</details>

<details>
<summary>What does training look like if the causal mask is missing?</summary>

The loss falls very fast to nearly 0, because each position can read its answer. The model then cannot write.

</details>
