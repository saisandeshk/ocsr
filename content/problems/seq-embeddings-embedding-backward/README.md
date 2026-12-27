---
name: seq-embeddings-embedding-backward
title: Who gets the gradient?
tags: [deep-learning, embeddings, backpropagation]
difficulty: Intermediate
---

## Statement

In the forward step, each token has [taken its row](seq-embeddings-token-embedding-lookup) from the table. In the backward step a gradient comes back for every place of the text, and has to go to the row that was used there. A token such as "the" stands in fifty places. Its row was used fifty times, so it gets the *sum* of fifty gradients. A token that did not come up gets nothing.

Write `embedding_backward(grad_output, token_ids, vocab_size)`.

| | shape | |
| --- | --- | --- |
| `token_ids` | any | the numbers that were looked up |
| `grad_output` | that shape, and $D$ behind it | the gradient for each place |
| result | $(V, D)$ | the gradient for the whole table |

### Example

Token 2 stands in two places. Its row gets both gradients. Token 1 does not come up.

```python
ids = np.array([2, 0, 2])
grad = np.array([[1.0, 10.0], [5.0, 50.0], [3.0, 30.0]])
print(embedding_backward(grad, ids, vocab_size=4))
```

```text output
[[ 5. 50.]
 [ 0.  0.]
 [ 4. 40.]
 [ 0.  0.]]
```

### Rules

- No loop over the places of the text.
- `grad_output` is not changed.

### Hints

<details>
<summary>Hint 1: why the short line is wrong</summary>

`table[ids] += grad` looks right. Try it with the example. NumPy reads `table[ids]`, adds, and writes back, and row 2 is written twice. What is lost?

</details>

<details>
<summary>Hint 2: a function that adds every time</summary>

`np.add.at(table, ids, grad)` carries out each of the additions, one after the other, also for a number that comes up again.

</details>

<details>
<summary>Hint 3: any shape</summary>

Does `np.add.at` need flat arrays? Look at what `table[ids]` has as its shape, and compare it with `grad_output`.

</details>

## Theory

### Why the sum

If a weight takes part in several places, a change of it changes all of them, and the changes in the loss add up. This holds for every weight that is used more than once: the filter of a convolution, the weights of a recurrent network at each time step, and here the row of a frequent token.

### Mostly zeros

In a batch with 2,000 different tokens out of 50,000, 96% of this gradient is zeros. Computing it is quick. But an optimizer such as Adam goes through all rows, also through those without a gradient, and *moves* them, because it still remembers earlier ones. For very large tables there are optimizers that only touch the rows that came up, and PyTorch has `nn.Embedding(..., sparse=True)` for it.

## Explanation

`table[ids] += grad` is one of the most frequent mistakes in NumPy. It is a reading, an addition and a writing. For a number that comes up twice, both additions start from the same old value, and the second writing covers the first. There is no error, and in a test in which every token comes up once, all is fine.

`np.add.at` works with any shape, since the index has the shape of the text and the gradient fits it, with the $D$ behind.

Another way is the matrix form: one-hot rows, turned over, times the gradients, `np.eye(V)[ids].T @ grad`. It shows that this is the backward step of an ordinary linear layer. For a real vocabulary it needs far too much memory.

## Afterwards

<details>
<summary>A token stands in five places of a text. Which gradient does its row in the embedding table get?</summary>

The sum of the gradients of the five places.

</details>

<details>
<summary>What is wrong with `table[ids] += grad` if a number comes up twice in `ids`?</summary>

Only one of the additions remains. Both start from the old value, and the last one is written. `np.add.at` carries out each of them.

</details>
