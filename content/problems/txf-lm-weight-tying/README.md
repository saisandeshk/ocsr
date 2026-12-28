---
name: txf-lm-weight-tying
title: Add a word to a model that shares its table
tags: [transformers, embeddings, llm, fine-tuning]
difficulty: Beginner
---

## Statement

Many models have [one table for both ends](txf-modern-untied-embeddings): it gives each word its vector at the start, and the scores of all words at the end. Now you want to teach such a model a new word, for example a mark that says where an answer begins. The table needs another row, at both ends, and after that it still has to be one table. Two equal copies would drift apart with the first training step.

- `compute_output_logits(hidden_states, embedding_table, tied, output_weight=None)` returns the scores `(..., V)` for vectors `(..., d)`. If `tied` is true, it uses the table of the start, otherwise `output_weight`. Both are `(V, d)`.
- `grow_vocabulary(embedding_table, output_weight, count)` returns both tables with `count` new rows at their end. Each new row is the mean of all old rows of its table. A model shares its table if `output_weight` and `embedding_table` are the same array. Then the two results have to be the same array too.

### Example

Two words with the scores -4 and -2. The new word gets their mean, so it does not win against the best one. The last line says whether the model still has a single table.

```python
E = np.array([[1.0, 0.0], [0.0, 1.0]])
h = np.array([-4.0, -2.0])
new_E, new_W = grow_vocabulary(E, E, count=1)
print(new_E)
print(compute_output_logits(h, new_E, tied=True))
print(new_W is new_E)
```

```text output
[[1.  0. ]
 [0.  1. ]
 [0.5 0.5]]
[-4. -2. -3.]
True
```

### Rules

- Whether a model shares its table is a question of identity, `is`, not of equal numbers. Two arrays that happen to be equal stay two.
- The arrays that are passed in keep their size and their numbers.

### Hints

<details>
<summary>Hint 1: one array or two</summary>

`a == b` compares numbers, and `a is b` asks whether both names mean the same array. After the table has grown, how often do you have to build a new one, if there was only one before?

</details>

<details>
<summary>Hint 2: rows below</summary>

`np.vstack` puts matrices on top of each other. How do you get `count` equal rows from a single one?

</details>

## Explanation

Why the mean, and not zeros? A row of zeros gives the score 0. That sounds neutral and is not: softmax only sees differences between scores, so a model is free to have all of its scores below 0. In the example, a row of zeros would win against -4 and -2, and the model would say a word that it has never seen. With the mean of all rows, the score is the mean of all scores, and that never beats the best one.

Random rows have the same danger if they are longer than the trained ones. Training then has to repair first what the start has spoiled.

It takes little to lose the shared array. Building a new table for each end returns equal numbers and passes a test for equality. After the first training step, the two differ, and a program that saves only one of them loses the other. In the Transformers library, `resize_token_embeddings` grows both ends and ties them again. Without a shared table, both ends have to grow as well: a model whose output table was forgotten can read the new word and never write it.

## Afterwards

<details>
<summary>What does it mean that a model ties its weights?</summary>

The table of word vectors at the start and the output layer are the same array. A change at one end is a change at the other.

</details>

<details>
<summary>Why does a new word get the mean of all rows and not zeros?</summary>

Its score is then the mean of all scores, which never wins. A score of 0 wins if all others are negative.

</details>
