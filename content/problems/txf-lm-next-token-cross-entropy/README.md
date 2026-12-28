---
name: txf-lm-next-token-cross-entropy
title: Each word is the answer to the one before it
tags: [llm, loss, training]
difficulty: Beginner
---

## Statement

A language model needs no labels. The text is the question and the answer: at each position, the right prediction is the word that stands one further. So a text of $T$ words gives $T - 1$ exercises at once, and all of them are solved in a single pass through the model.

```text
words          the   cat   sat   down
scores at       0     1     2     3
right answer   cat   sat   down   -
```

At each position, the loss is $-\log p$ of the right answer, where $p$ is the softmax of the scores at that position.

- `token_losses(logits, token_ids)` returns the loss at each position that has an answer. `logits` is `(..., T, V)`, `token_ids` is `(..., T)`, and the result `(..., T-1)`.
- `next_token_cross_entropy_loss(logits, token_ids)` returns the mean of all of them, a `float`. This is what is trained.

### Example

Three words out of a vocabulary of 3. At position 0, the model favors word 2, and word 2 comes: a small loss. At position 1 it has no opinion, so the loss is $\log 3$. The scores at the last position are not used, because nobody knows what comes next.

```python
logits = np.array([[0.0, 0.0, 3.0], [1.0, 1.0, 1.0], [9.0, 0.0, 0.0]])
ids = np.array([1, 2, 0])
print(token_losses(logits, ids).round(4))
print(round(next_token_cross_entropy_loss(logits, ids), 4))
```

```text output
[0.0949 1.0986]
0.5968
```

### Rules

- The scores can be in the thousands without `nan` or `inf`.
- `...` stands for any number of axes. There are at least two words. Nothing that is passed in is changed.
- No loops.

### Hints

<details>
<summary>Hint 1: two slices</summary>

The scores at position 0 belong to word 1. Which position has no answer? And which word is never predicted? Cut both off, and the rest fits together.

</details>

<details>
<summary>Hint 2: no detour over the probability</summary>

A probability of $e^{-1000}$ is rounded to 0, and its logarithm is lost. What is $\log \frac{e^{z_i}}{\sum_j e^{z_j}}$, if you take the logarithm of the fraction first?

</details>

<details>
<summary>Hint 3: one number from each row</summary>

`np.take_along_axis` picks along the last axis. It needs an index array with as many axes as the logits.

</details>

## Explanation

The shift goes in one direction, and the other one does not crash. If you compare the scores at position `t` with word `t - 1`, or with word `t` itself, the shapes fit as well. A model that is trained like that learns to repeat its input. The loss falls to nearly 0 within a few steps, which looks like success. When a loss is too good, look at the shift first, and at [the mask](txf-lm-full-forward-pass) second.

The largest score of each row is subtracted before `np.exp`. This changes nothing in the softmax and keeps every exponent at 0 or below. The logarithm is taken of the sum only, never of a single probability.

At the start of training, a model knows nothing, and the loss is about $\log V$. For 50,257 words that is 10.8. If your first loss is much larger, the model starts with strong opinions, and its [first weights](txf-block-stack-blocks) are too large.

In PyTorch, one writes `F.cross_entropy(logits[:, :-1].reshape(-1, V), ids[:, 1:].reshape(-1))`. The models of the Transformers library do the shift inside when they are given `labels`. Who shifts the labels as well, trains the model to predict the word after the next.

## Afterwards

<details>
<summary>How many exercises does a text of T words give a language model?</summary>

T − 1. Every word but the first is an answer, and the scores at the last position have none.

</details>

<details>
<summary>What is the loss of a model that knows nothing?</summary>

log V, with V words in the vocabulary.

</details>

<details>
<summary>The loss falls to nearly 0 within a few steps. What do you look at?</summary>

Whether the answers are shifted by one, and whether the causal mask works. In both cases the model can read what it should predict.

</details>
