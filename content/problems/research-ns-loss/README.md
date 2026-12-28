---
name: research-ns-loss
title: Pull one word closer, push a few away
tags: [word2vec, embeddings, contrastive-learning]
difficulty: Intermediate
---

## Statement

Word2vec learns vectors for words by asking which words stand near each other. With a softmax over a vocabulary of 100,000 words, every single step would have to touch all 100,000. *Negative sampling* asks an easier question: "is this a real pair, or did I make it up?" For each real pair, a few made-up ones with random words are enough.

Let $v$ be the vector of the center word, $u$ that of the word that really stands beside it, and $u_1, \dots, u_k$ those of $k$ random words. With $\sigma(z) = 1 / (1 + e^{-z})$, the loss is

$$L = -\log \sigma(u \cdot v) - \sum_{n=1}^{k} \log \sigma(-u_n \cdot v)$$

One step of gradient descent changes only these $k + 2$ vectors.

Write `ns_step(v, u, U_neg, rate)`. `v` and `u` are $(D,)$, `U_neg` is $(k, D)$. Return a tuple: the loss *before* the step, as a `float`, and the new `v`, `u` and `U_neg`, each moved against its gradient by `rate` times that gradient.

### Example

At the start, the real pair fits worse than the made-up ones. After fifty steps it is the other way round.

```python
rng = np.random.default_rng(2)
v, u, U_neg = rng.normal(size=4), rng.normal(size=4), rng.normal(size=(2, 4))
print((u @ v).round(2), (U_neg @ v).round(2))
for step in range(51):
    loss, v, u, U_neg = ns_step(v, u, U_neg, rate=0.1)
    if step % 25 == 0:
        print(step, round(loss, 3))
print((u @ v).round(2), (U_neg @ v).round(2))
```

```text output
-2.01 [0.7  0.41]
0 4.156
25 0.098
50 0.042
4.52 [-4.15 -4.24]
```

### Rules

- All gradients are taken at the old vectors. The new `u` must not depend on the new `v`.
- The loss is right for dot products of any size: $-\log \sigma(-1000)$ is 1000, not `inf`, and there is no warning.
- New arrays are returned. Those passed in are not changed.

### Hints

<details>
<summary>Hint 1: the slope of one term</summary>

$-\log \sigma(z)$ has the derivative $\sigma(z) - 1$, and $-\log \sigma(-z)$ has $\sigma(z)$. What is that in words, if $\sigma(z)$ is the probability of "real pair"?

</details>

<details>
<summary>Hint 2: who pulls at v?</summary>

$v$ occurs in every term, and each $u$ in only one.

</details>

<details>
<summary>Hint 3: without overflow</summary>

$-\log \sigma(z) = \log(1 + e^{-z})$. NumPy has `np.logaddexp(a, b)`, which computes $\log(e^a + e^b)$ safely.

</details>

## Theory

### Every vector moves along the other one

Let $z = u \cdot v$. With the target $t = 1$ for the real pair and $t = 0$ for a made-up one, both derivatives by $z$ are the same thing, *believed minus true*:

$$\frac{\partial L}{\partial z} = \sigma(z) - t$$

By the chain rule, the gradient for $u$ is $(\sigma(z) - t)\, v$, and the one for $v$ adds up $(\sigma(z_n) - t_n)\, u_n$ over all $k + 1$ words. So for the real pair, both vectors move toward each other, and the more so, the less the pair was believed. For the made-up ones they move apart.

### What the dot products become

Suppose there is room for every pair to get the score it likes. The pair $(w, c)$ comes up as a real one with the probability $P(w, c)$, and as a made-up one with $k\, P(w)\, P(c)$, if the random words are drawn as often as they occur. The best answer to "real or not" is then

$$\sigma(z) = \frac{P(w, c)}{P(w, c) + k\, P(w) P(c)} \quad\Longrightarrow\quad z = \log \frac{P(w, c)}{P(w)\, P(c)} - \log k$$

So the dot product learns how much more often two words stand together than by chance. No one has told the method about this quantity.

## Explanation

The softmax would need the sum over all words for each step. Here the cost depends only on $k$, which is 5 to 20 for small collections of text, and 2 to 5 for large ones.

The random words are not drawn exactly as often as they occur, but with $P(w)^{3/4}$. Rare words come up a little more often in this way than they would.

Using the new $v$ for the gradient of $u$ is a mistake that hardly shows: the loss still falls. But it is no longer the gradient of $L$. Compute all three first, then move.

Each word has two vectors, one as a center and one as a neighbor. Hardly any word stands beside itself, and with a single vector the dot product $v \cdot v$ could not be small. After training one keeps the first table, or the mean of both.

[The loss for a whole batch](lm-skip-gram-negative-sampling), with its tables, is a problem of its own.

## Afterwards

<details>
<summary>Which question does negative sampling ask instead of "which word comes next"?</summary>

Whether a given pair is a real one or was made up with a random word.

</details>

<details>
<summary>How many vectors change in one step with $k$ random words?</summary>

$k + 2$: the center word, its real neighbor, and the $k$ random ones.

</details>

<details>
<summary>What does the dot product of two word vectors approach in this training?</summary>

The logarithm of how much more often they stand together than by chance, minus $\log k$.

</details>
