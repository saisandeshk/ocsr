---
name: research-rope-rotate
title: The same rotation, and weights that do not fit
tags: [transformers, embeddings, conversion]
difficulty: Advanced
---

## Statement

Somebody loads the weights of a model into another program. All shapes fit, nothing complains, and the model writes nonsense. A frequent reason is [RoPE](seq-embeddings-rope): it turns pairs of numbers, and programs do not agree on which numbers form a pair. In the original program of Llama, neighbors are a pair: numbers 0 and 1, 2 and 3 and so on. In the library `transformers`, number $i$ belongs to number $i + d/2$.

```text
d = 6      neighbors:  (0,1) (2,3) (4,5)        halves:  (0,3) (1,4) (2,5)
```

In both cases, pair $i$ is a point $(a, b)$ that is turned by an angle $\alpha_i$, to $(a \cos\alpha - b \sin\alpha,\; a \sin\alpha + b\cos\alpha)$.

- `turn_neighbors(x, angles)` turns the rows of `x`, $(T, d)$, with neighbors as pairs. `angles` is $(T, d/2)$.
- `turn_halves(x, angles)` does the same with halves as pairs.
- `convert(W, heads)` makes a matrix fit that was trained with neighbors. `W` is $(\text{heads} \cdot d, D)$ and turns a word $x$ into the queries $Wx$ of all heads (or into the keys): the first $d$ numbers belong to the first head, and so on. Return the matrix with its rows in another order, so that `turn_halves` gives the same attention scores with it as `turn_neighbors` with the old one.

### Example

A row with three pairs, turned by a quarter circle, a half circle and not at all. Then a head computes its score in three ways: as it was trained, with the other program, and with the other program after converting.

```python
x = np.array([[1.0, 0.0, 2.0, 0.0, 3.0, 0.0]])
print(turn_neighbors(x, np.array([[np.pi / 2, np.pi, 0.0]])).round(3) + 0.0)

rng = np.random.default_rng(0)
Q, K = rng.normal(size=(2, 6, 4))
word, other = rng.normal(size=(2, 1, 4))
angles = rng.normal(size=(2, 3))

def score(turn, Q, K):
    q, k = turn(word @ Q.T, angles[:1]), turn(other @ K.T, angles[1:])
    return round(float((q @ k.T)[0, 0]), 4)

print(score(turn_neighbors, Q, K), score(turn_halves, Q, K))
print(score(turn_halves, convert(Q, heads=1), convert(K, heads=1)))
```

```text output
[[ 0.  1. -2.  0.  3.  0.]]
2.8276 4.6285
2.8276
```

### Rules

- $d$ is even.
- `x` and `W` are not changed. The rows of the converted matrix are those of the old one.
- No loop over words or pairs.

### Hints

<details>
<summary>Hint 1: a point in the plane is a complex number</summary>

A pair $(a, b)$ is the number $a + b\,i$, and turning by $\alpha$ is multiplying by $e^{i\alpha}$. `x[:, 0::2]` and `x[:, 1::2]` are the two parts for neighbors. What are they for halves?

</details>

<details>
<summary>Hint 2: which row goes where</summary>

Take one head with $d = 6$. The new program takes the numbers 0 and 3 as its first pair. The old one took 0 and 1. So what has to stand in the new places 0 to 5?

</details>

<details>
<summary>Hint 3: every head by itself</summary>

`W.reshape(heads, d, D)` gives each head its own axis. Inside of a head, first come the rows with even numbers, then those with odd ones.

</details>

## Theory

### Why both are right

A model starts with random weights, and no order of the numbers in a query is better than another. If all pairs are formed in one way during the training, the matrix learns to put matching numbers in the right places. Both programs would have learned equally well. The trouble begins only when one of them takes the weights of the other.

Converting works because a score is a sum over all $d$ numbers, $q \cdot k = \sum_j q_j k_j$. The order of the terms does not matter, as long as it is the same for $q$ and $k$. So the rows of the matrix may be moved, for the queries and the keys in the same way.

### What stays as it is

The values are not turned, so their matrix is not touched. The same goes for the matrix behind the attention. Only two matrices in each layer have to be converted.

## Explanation

The two programs also differ in taste. With complex numbers, the code is the formula. With halves, one needs only `concat(-x2, x1)`, which every kind of hardware can do.

The mistake is hard to find, since everything looks right: the shapes, the norms, even the first word, whose angles are all 0. The scores go wrong a little more with every word. If a converted model writes one good word and then nonsense, look here.

A test that finds it at once: run both programs on the same short text and compare the scores of the output layer number by number. It is the first thing to do after any conversion.

## Afterwards

<details>
<summary>A converted model writes nonsense although all shapes fit. Where may the mistake be?</summary>

In the pairs of the rotary positions: the programs may form them from other numbers. Then the rows of the matrices for queries and keys have to be reordered.

</details>

<details>
<summary>Why may the numbers inside of queries and keys be put into another order?</summary>

A score is a sum over products, and the order of the terms does not matter, as long as both are reordered in the same way.

</details>
