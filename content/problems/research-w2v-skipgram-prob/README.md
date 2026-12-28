---
name: research-w2v-skipgram-prob
title: One pair of words moves the whole dictionary
tags: [word-vectors, gradients, softmax]
difficulty: Intermediate
---

## Statement

In a text stands "the river *bank* was steep". Given the word in the middle, a model has to say which words stand near it. Every word has two vectors: one for when it is in the middle, and one for when it is a neighbor. The probability that word $o$ is a neighbor of the word with the vector $v$ is a softmax over the whole dictionary:

$$p_j = \frac{e^{u_j \cdot v}}{\sum_{k} e^{u_k \cdot v}} \qquad L = -\ln p_o$$

$u_j$ is row $j$ of $U$, with the shape $(V, d)$. To learn from this one pair, one needs the gradient, and the gradient shows why nobody does it like that for large dictionaries.

Write `loss_and_gradients(v, U, o)`. Return three things: the loss $L$ as a `float`, its derivative with respect to $v$, $(d,)$, and with respect to $U$, $(V, d)$.

### Example

A dictionary of five words, and the pair says that word 2 is a neighbor. Its vector is pulled towards $v$. All other rows are pushed away, those that were likely the most.

```python
v = np.array([1.0, 0.0])
U = np.array([[2.0, 0.0], [0.0, 1.0], [1.0, 1.0], [-1.0, 0.0], [0.0, -2.0]])
loss, dv, dU = loss_and_gradients(v, U, 2)
print(round(loss, 3), dv.round(2))
print(dU.round(2))
```

```text output
1.524 [ 0.37 -0.86]
[[ 0.59  0.  ]
 [ 0.08  0.  ]
 [-0.78 -0.  ]
 [ 0.03  0.  ]
 [ 0.08  0.  ]]
```

### Rules

- Scores can be in the hundreds without an overflow.
- `v` and `U` are not changed.

### Hints

<details>
<summary>Hint 1: from the loss to the scores</summary>

First take the derivative with respect to the score $s_j = u_j \cdot v$ of each word. For a softmax with a cross-entropy, it is the probability $p_j$, minus 1 for the right word.

</details>

<details>
<summary>Hint 2: from the scores to the vectors</summary>

The score of word $j$ depends on $u_j$ and $v$. If you know how much the loss changes with $s_j$, what does a change of $u_j$ do? $v$ takes part in all scores, so its derivative is a sum over all words.

</details>

## Theory

### The gradient

With $e_j = p_j - [j = o]$, the chain rule gives

$$\frac{\partial L}{\partial u_j} = e_j\, v \qquad\qquad \frac{\partial L}{\partial v} = \sum_j e_j\, u_j = \Big(\sum_j p_j u_j\Big) - u_o$$

The second one can be read: $v$ is moved away from the neighbor that the model *expected* on average, and towards the one that really came. When both are the same, there is nothing to learn.

### The price

No $p_j$ is ever 0. So every row of $U$ gets a gradient from every single pair. With 100,000 words and vectors of 300 numbers, that is 30 million numbers to change, for one pair out of billions. The one pull towards the right word is worth it. The 99,999 tiny pushes are not.

That is why word2vec asks an easier question: is this word a real neighbor, or one that was drawn at random? Then only the right word and a handful of random ones are touched, and [the rest stays as it is](lm-skip-gram-negative-sampling).

## Explanation

The loss is computed from the logarithm of the sum and not from the probability. If $p_o$ is $10^{-400}$, it is 0 as a float, and its logarithm $-\infty$. The difference of the logarithms is a number like any other.

Large language models do pay this price. Their last layer is the same softmax over 100,000 tokens, for every token of the text. There it is one layer among many, and the graphics card computes the rows side by side. For a model that consists of nothing else, it is everything.

`np.outer(e, v)` gives the gradient for all rows at once: each row is $v$ times one number.

## Afterwards

<details>
<summary>What is the derivative of -log softmax with respect to the scores?</summary>

The probabilities, minus 1 at the right answer.

</details>

<details>
<summary>Why is a full softmax expensive for learning word vectors?</summary>

Every pair changes the vectors of all words in the dictionary, since no probability is exactly 0. Negative sampling touches only a few.

</details>
