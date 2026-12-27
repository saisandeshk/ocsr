---
name: lm-glove-weighted-loss
title: "GloVe: fit the logarithms of the counts"
tags: [embeddings, glove]
difficulty: Intermediate
---

## Statement

GloVe learns word vectors from a table. First it counts, over a whole collection of texts, how often word $j$ appears near word $i$. Then it looks for vectors whose dot products give the logarithms of these counts. Two things need care: most pairs of words never meet, and a few meet millions of times.

**The weight.** `glove_weight(x, x_max, alpha)` takes counts of any shape and says how much each should matter. Rare pairs are noise and count little. From `x_max` on, all count the same:

$$f(x) = \begin{cases} (x / x_{\max})^{\alpha} & x < x_{\max} \\ 1 & \text{otherwise} \end{cases}$$

**The loss.** `glove_loss(W, W_tilde, b, b_tilde, X, x_max, alpha)` takes the table of counts `X`, `(V, V)`, the vectors `W` of the words and `W_tilde` of their contexts, both `(V, d)`, and a bias for each of them, `b` and `b_tilde`, both `(V,)`. It returns

$$J = \sum_{i,j \,:\, X_{ij} > 0} f(X_{ij}) \left( w_i \cdot \tilde w_j + b_i + \tilde b_j - \log X_{ij} \right)^2$$

### Example

Two words that met 100 times and never met themselves. All vectors and biases are 0, so each of the two pairs is wrong by $\log 100$. With a larger `x_max` the same mistake costs less.

```python
print(glove_weight(np.array([0, 1, 16, 100, 5000]), 100, 0.5))
X = np.array([[0.0, 100.0], [100.0, 0.0]])
W, b = np.zeros((2, 3)), np.zeros(2)
for x_max in (100, 400):
    print(round(glove_loss(W, W, b, b, X, x_max, 0.5), 3))
print(round(2 * np.log(100) ** 2, 3))
```

```text output
[0.  0.1 0.4 1.  1. ]
42.415
21.208
42.415
```

### Rules

- A pair with a count of 0 does not count at all, whatever its vectors are. Never take the logarithm of 0, not even to throw the result away: NumPy warns about it, and $0 \cdot \infty$ is `nan`.
- `W` and `W_tilde` are different arrays. `X` need not be symmetric.
- `glove_loss` returns a sum, not a mean, as a `float`, and has no loop.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: a cap without a condition</summary>

If $x / x_{\max}$ is never more than 1, the power is never more than 1 either. Which function of NumPy takes the smaller of two numbers in every place?

</details>

<details>
<summary>Hint 2: only the pairs that met</summary>

`np.nonzero(X)` gives the rows and the columns of all places that are not 0. What do you get if you index `X` with both of them?

</details>

<details>
<summary>Hint 3: one prediction for each pair</summary>

With the rows `i` and the columns `j` in hand, `W[i]` and `W_tilde[j]` have one vector for each pair. The dot product of the vectors in the same row is a product and a sum along the last axis.

</details>

## Theory

### Why the logarithm of a count

How do two words $i$ and $j$ differ in meaning? Look at a third word $k$ and compare how often it meets each of them. *Ice* and *steam* differ in how often *solid* is near, and hardly in how often *water* is. What tells them apart is the ratio $X_{ik} / X_{jk}$. If the dot products give the logarithms,

$$(w_i - w_j) \cdot \tilde w_k + b_i - b_j = \log X_{ik} - \log X_{jk} = \log \frac{X_{ik}}{X_{jk}}$$

then the difference of two word vectors holds these ratios. That is why directions between word vectors mean something. The biases take up how frequent each word is by itself, so the vectors do not have to.

## Explanation

The sum runs over the pairs that met, and so does the code. `np.nonzero` gives their places, and from there on every array has one entry for each pair. No logarithm of 0 is ever taken. A prediction for all pairs, `W @ W_tilde.T`, works as well, if you leave out the zeros before the logarithm. But a vocabulary of 400 000 words has $1.6 \cdot 10^{11}$ pairs, and nearly all of them never met. Real programs store only the others, and their loss costs as much as there are entries.

It looks as if $f(0) = 0$ would take care of the zeros. It does not: $\log 0$ is $-\infty$, its square is $\infty$, and $0 \cdot \infty$ is `nan`, which turns the whole sum into `nan`.

The paper takes $\alpha = 3/4$ and $x_{\max} = 100$, and the sum $W + \tilde W$ as the word vectors in the end. Its counts are not whole numbers, because a word at distance $d$ adds $1/d$.

## Afterwards

<details>
<summary>What does GloVe fit to the dot product of two word vectors?</summary>

The logarithm of how often the two words appear near each other, up to a bias for each word.

</details>

<details>
<summary>Why is the weight f(x) capped at 1?</summary>

A few pairs with very frequent words meet millions of times. Without the cap they would decide the loss almost alone.

</details>

<details>
<summary>The weight of a count of 0 is 0. Why must the pair be left out all the same?</summary>

The term has $\log 0 = -\infty$ in it, and $0 \cdot \infty$ is `nan`. One such pair spoils the sum.

</details>
