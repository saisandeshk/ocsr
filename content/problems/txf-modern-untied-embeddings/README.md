---
name: txf-modern-untied-embeddings
title: "One matrix at both ends of a model"
tags: [transformers, embeddings, llm]
difficulty: Intermediate
---

## Statement

At its start, a language model looks up a vector for each word. At its end, it compares its own vector with one for every word of the vocabulary. Both tables have the shape `(V, d)`, one row for a word. The smallest GPT-2 uses the same table twice. With a second one, its 124 million numbers would be 163 million. Llama 3 with 8 billion parameters has two. If there is one, its gradient comes from both ends, and that is where the mistakes happen.

**The end of the model.** Both functions turn vectors `(..., d)` into scores for all words, `(..., V)`: the dot product of each vector with each row of the table.

- `output_projection_tied(hidden_states, embedding_table)`: with the table of the start.
- `output_projection_untied(hidden_states, output_weight)`: with a table of its own.

**The gradient of a shared table.** `tied_embedding_gradient(token_ids, grad_embedded, hidden_states, grad_logits)` returns the gradient of the loss with respect to the shared table, `(V, d)`. The backward pass has reached both ends already and gives you:

| argument | shape | |
|---|---|---|
| `token_ids` | `(...)` | the words that were looked up |
| `grad_embedded` | `(..., d)` | gradient at the looked-up vectors |
| `hidden_states` | `(..., d)` | the vectors that went into the projection |
| `grad_logits` | `(..., V)` | gradient at the scores |

### Example

A vocabulary of 4 words, and the text 2, 0, 2. If the gradient at the scores is 0, only the start counts: word 2 was looked up twice and collects both rows, and the words 1 and 3 get nothing. If the gradient at the start is 0 instead, every word gets something, because every word had a score.

```python
ids = np.array([2, 0, 2])
g = np.array([[1.0, 0], [0, 1], [5, 0]])
h = np.array([[1.0, 1], [2, 0], [0, 3]])
p = np.array([[0.1, 0.2, -0.4, 0.1]] * 3)
print(tied_embedding_gradient(ids, g, h, 0 * p))
print(tied_embedding_gradient(ids, 0 * g, h, p).round(2))
```

```text output
[[0. 1.]
 [0. 0.]
 [6. 0.]
 [0. 0.]]
[[ 0.3  0.4]
 [ 0.6  0.8]
 [-1.2 -1.6]
 [ 0.3  0.4]]
```

### Rules

- `...` stands for any number of axes, for example `(T,)` or `(B, T)`. The gradient has no such axes: all texts are summed up.
- A word that occurs several times collects the gradients of all its places.
- No loop over words. Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: two uses, one sum</summary>

A matrix that is used in two places gets a gradient from each of them. What has to be done with the two?

</details>

<details>
<summary>Hint 2: the end</summary>

There, the table is the weight of a [linear layer](dl-training-linear-backward) without a bias. How does its gradient come from the inputs and the gradient at the outputs? With more axes in front, make the arrays two-dimensional first.

</details>

<details>
<summary>Hint 3: the start</summary>

Row `ids[i]` gets the gradient of place `i`. What does `table[ids] += g` do when a word is in `ids` twice? NumPy has a function that adds as often as the index says.

</details>

## Theory

### A lookup is a matrix product too

Write each word as a vector with a single 1, and stack them to a matrix $X$ of shape `(T, V)`. The lookup is then $X E$, and with $G$ as the gradient at the result, the gradient at $E$ is

$$X^\top G$$

Each row of $X$ has one 1, so this product adds row $i$ of $G$ to row `ids[i]` of the result. Two places with the same word add to the same row.

## Explanation

At the end, the scores are $Z = H E^\top$, so the gradient at $E$ is $G_z^\top H$. Every word gets a part, since each took part in the softmax. At the start, only the words of the text get one.

`grad[ids] += g` reads all rows, adds, and writes them back. If a word occurs twice, the second write overwrites the first, and one gradient is lost without a message. `np.add.at` does one addition after the other.

In PyTorch, one line makes two layers share a table: `model.lm_head.weight = model.embedding.weight`. There is one tensor then, and the backward pass adds both parts to its `.grad`. If you copy the values instead of sharing the tensor, both are equal at first and drift apart with the first step.

Sharing pays in small models. In one with 1 billion parameters, a second table can be a fifth more. In large ones it is a small share, and two tables leave the model more freedom: a word that is read and a word that is written do not need the same vector.

## Afterwards

<details>
<summary>What does tying the embeddings mean?</summary>

The table that turns words into vectors at the start is also the one that turns vectors into scores at the end.

</details>

<details>
<summary>Where does the gradient of a shared table come from?</summary>

From both ends, as a sum. The start gives something to the words that occur, and the end gives something to all words.

</details>

<details>
<summary>Why is `grad[ids] += g` wrong for a lookup?</summary>

If a word occurs several times, only its last place counts. `np.add.at(grad, ids, g)` adds all of them.

</details>
