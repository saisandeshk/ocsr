---
name: lm-skip-gram-negative-sampling
title: "Skip-gram: tell a neighbor from a random word"
tags: [embeddings, word2vec]
difficulty: Intermediate
---

## Statement

Words that stand in the same surroundings have similar meanings. Word2vec turns this into a small game: for a word in the middle, tell its real neighbors from words drawn at random. A model that plays it well has learned a vector for each word, and similar words have similar vectors.

**The pairs.** `skipgram_pairs(token_ids, window)` returns a list of pairs `(center, context)`. The contexts of a position are the tokens at most `window` places to its left or right, without the position itself.

**The loss.** Every word has two vectors: a row of `W_in` for when it is the center, and a row of `W_out` for when it is the context. Both arrays are `(V, d)`. `sgns_loss(W_in, W_out, center, context, negatives)` takes `B` pairs as `center` and `context`, both `(B,)`, and `K` random words for each pair, `negatives` of shape `(B, K)`. For one pair with the center vector $v$, the real neighbor $u_o$ and the random words $u_1 \dots u_K$, the loss is

$$L = -\log \sigma(u_o \cdot v) - \sum_{k=1}^{K} \log \sigma(-u_k \cdot v)$$

The function returns the mean of $L$ over the pairs.

### Example

Three words with vectors of two numbers. The center has the vector `[2, 0]`, so only the first column counts. Word 1 points the same way and word 2 the other way. The loss is small if word 1 is the neighbor and word 2 is the random word, and large if it is the other way round.

```python
print(skipgram_pairs([7, 8, 9], window=1))
W_in = np.array([[2.0, 0.0], [0.0, 0.0], [0.0, 0.0]])
W_out = np.array([[0.0, 0.0], [1.0, 5.0], [-1.0, 3.0]])
for real, random in ((1, 2), (2, 1)):
    center, context = np.array([0]), np.array([real])
    loss = sgns_loss(W_in, W_out, center, context, np.array([[random]]))
    print(round(loss, 3))
```

```text output
[(7, 8), (8, 7), (8, 9), (9, 8)]
0.254
4.254
```

### Rules

- The pairs come in the order of the centers, and for each center in the order of the contexts, from left to right. At the edges of the text there are fewer of them.
- The loss is a sum over the `K` random words and a mean over the `B` pairs, as a `float`.
- `sgns_loss` has no loop.
- Scores may be large. A score of 1000 for a random word costs 1000, not `inf`. `np.logaddexp` is allowed.

### Hints

<details>
<summary>Hint 1: the edges of the text</summary>

For position `i` the contexts run from `i - window` to `i + window`. Which of these positions do not exist when `i` is 0, or the last one? `max` and `min` cut the range to the text.

</details>

<details>
<summary>Hint 2: shapes before formulas</summary>

`W_in[center]` has the shape `(B, d)`. What are the shapes of `W_out[context]` and `W_out[negatives]`? The scores should come out as `(B,)` and `(B, K)`.

</details>

<details>
<summary>Hint 3: the logarithm of a sigmoid</summary>

$-\log \sigma(x) = \log(1 + e^{-x})$. That is `np.logaddexp(0, -x)`, since $e^0 = 1$. What becomes of $-\log \sigma(-x)$?

</details>

## Theory

### What a step of training does

The derivative of $-\log \sigma(x)$ is $\sigma(x) - 1$, and that of $-\log \sigma(-x)$ is $\sigma(x)$. For the center vector this gives

$$\frac{\partial L}{\partial v} = -\bigl(1 - \sigma(u_o \cdot v)\bigr)\, u_o + \sum_k \sigma(u_k \cdot v)\, u_k$$

A step against the gradient moves $v$ toward its real neighbor and away from the random words. Each push is as strong as the mistake: a pair that is judged right already hardly moves anything.

Two words with the same neighbors are pulled toward the same vectors, so they end up close to each other, although they may never stand side by side.

## Explanation

All vectors are taken with one index each. `W_out[negatives]` has the shape `(B, K, d)`, and `einsum("bkd,bd->bk", …)` multiplies each of them with the center of its own pair. If you write `W_out[negatives] @ v.T` instead, every random word meets the center of every pair. The shape `(B, K, B)` gives it away, unless a sum hides it.

`np.logaddexp(0, x)` computes $\log(1 + e^x)$ without forming $e^x$. With a sigmoid and a logarithm, a score of 1000 for a random word gives $\log 0$.

Why random words at all? A softmax over the vocabulary would need the score of every word for each pair, some hundred thousand of them. Here it is `K + 1`. The word2vec paper takes 5 to 20 random words, and draws them by their frequency to the power of 3/4, so that rare words appear a little more often than they do in the text.

After training, most programs keep `W_in` as the word vectors and throw `W_out` away.

## Afterwards

<details>
<summary>What does negative sampling replace, and why?</summary>

The softmax over the whole vocabulary. Instead of the scores of all words, each pair needs the score of its real neighbor and of a few random words.

</details>

<details>
<summary>All vectors are 0. What is the loss with K random words?</summary>

$(1 + K) \log 2$. Every score is 0, so each of the $1 + K$ decisions is a guess with probability 1/2.

</details>

<details>
<summary>Why do two words with a similar meaning get similar vectors, even if they never stand next to each other?</summary>

They have the same neighbors, so training pulls both toward the same context vectors.

</details>
