---
name: seq-embeddings-token-embedding-lookup
title: A row for each token
tags: [deep-learning, embeddings, indexing]
difficulty: Beginner
---

## Statement

A model cannot calculate with token 4,711. The number is only a name, and token 4,712 has nothing to do with it. So every token gets a short list of numbers, its *embedding*, and these are what the network works with. At the beginning they are random. During training they move until tokens that are used alike have similar numbers.

All embeddings stand in a table with one row for each token. Looking one up means taking a row.

Write `embedding_forward(token_ids, embedding_table)`. `embedding_table` has the shape $(V, D)$: $V$ tokens with $D$ numbers each. `token_ids` holds whole numbers from 0 to $V - 1$ in *any* shape: a single token, a sentence, or a batch of sentences. The result has this shape and one more axis of the length $D$ behind it.

A token number that does not exist has to be an error. NumPy lets one of them pass: $-1$ is the last row for it.

### Example

```python
table = np.array([[0.0, 0.1], [1.0, 1.1], [2.0, 2.1]])
print(embedding_forward(np.array([2, 0, 2]), table))
batch = np.array([[0, 1, 2], [1, 1, 0]])
print(embedding_forward(batch, table).shape)
```

```text output
[[2.  2.1]
 [0.  0.1]
 [2.  2.1]]
(2, 3, 2)
```

### Rules

- A token number below 0, or of $V$ and more, raises an `IndexError`.
- No loop over the tokens.
- Changing the result does not change the table.

### Hints

<details>
<summary>Hint 1: an array as an index</summary>

`table[ids]` with an array `ids` takes a row for each number in it. Which shape has the result if `ids` has two axes?

</details>

<details>
<summary>Hint 2: numbers below 0</summary>

What does `table[-1]` return? You have to ask for this case yourself, for all numbers at once.

</details>

## Theory

### It is a linear layer

Write each token as a row of zeros with a single 1, its [one-hot](math-one-hot-encoding) form. This row times the table gives exactly the row of the token: every other row is multiplied by 0. So an embedding is a linear layer without a bias, whose input is one-hot.

Nobody computes it that way. With $V = 50{,}000$ and $D = 768$, each token would need 38 million multiplications to find out that all but 768 of them were with 0. Taking the row does the same for nothing.

### How large it is

This table has 38 million weights, a third of all in the small GPT-2. Many models use the same table a second time at the end, to turn numbers back into tokens.

## Explanation

The whole function is `embedding_table[token_ids]`. It works for every shape, since NumPy puts the shape of the index in front of what is left of the table. And it is a copy, because an index array can pick any rows in any order.

The check matters more than it seems. $-1$ is a popular sign for "no token here", in labels for example. If it gets into the input by mistake, the model reads the last token of the vocabulary and nobody notices. PyTorch raises an error for it: `index out of range in self`. On a GPU the message is an obscure one about a `device-side assert`, and it comes some lines later. Running the program on the CPU once then shows the real place.

## Afterwards

<details>
<summary>What is an embedding layer, seen as a matrix product?</summary>

One-hot rows times the table. Only the row of the token is multiplied by 1, so one takes this row directly.

</details>

<details>
<summary>Token numbers have the shape (8, 256), and the table is (50000, 768). What is the shape of the result?</summary>

(8, 256, 768): the shape of the numbers, and behind it the length of an embedding.

</details>
