---
name: research-sinusoidal-positional-encoding
title: "Sinusoidal positions: a step is a rotation"
tags: [transformers, embeddings]
difficulty: Advanced
---

## Statement

Attention does not see the order of words. If you shuffle a sentence, every word gets the same vector as before. So the position has to be written into the vectors themselves. The paper on the transformer adds sines and cosines of different speeds, two numbers for each speed $\omega_i$:

$$\text{PE}[t, 2i] = \sin(\omega_i t) \qquad \text{PE}[t, 2i + 1] = \cos(\omega_i t) \qquad \omega_i = 10000^{-2i/d}$$

**The table.** `sinusoidal_positional_encoding(T, d)` returns it for the positions 0 to `T - 1`, with the shape `(T, d)`.

**A step.** The authors chose this form because a step of $k$ positions is the same linear map everywhere, so a layer can learn to look "three words back". `shift_matrix(k, d)` returns this map: a matrix $M_k$ of shape `(d, d)` with

$$\text{PE}[t + k] = \text{PE}[t]\, M_k \quad \text{for every } t$$

### Example

Four numbers mean two speeds, 1 and 1/100. The first pair moves fast and the second slowly. The matrix for one step takes row 0 to row 1, and row 1 to row 2.

```python
pe = sinusoidal_positional_encoding(3, 4)
print(pe.round(3))
print((pe[:2] @ shift_matrix(1, 4)).round(3))
```

```text output
[[ 0.     1.     0.     1.   ]
 [ 0.841  0.54   0.01   1.   ]
 [ 0.909 -0.416  0.02   1.   ]]
[[ 0.841  0.54   0.01   1.   ]
 [ 0.909 -0.416  0.02   1.   ]]
```

### Rules

- `d` is even.
- The sine stands in the even columns and the cosine in the odd ones.
- `k` may be negative, for a step back. $M_k$ does not depend on `t`.
- No loop.

### Hints

<details>
<summary>Hint 1: a table of angles</summary>

All you need are the angles $\omega_i t$ for each position and each speed, a table of shape `(T, d / 2)`. Which two arrays give it by broadcasting? `np.arange(0, d, 2)` holds the numbers $2i$.

</details>

<details>
<summary>Hint 2: every second column</summary>

`a[:, 0::2]` is every second column from the first one on, and you can assign to it.

</details>

<details>
<summary>Hint 3: a step for one pair</summary>

Write down $\sin(\omega t + \omega k)$ and $\cos(\omega t + \omega k)$ with the addition formulas. Each is a sum of two terms, with $\sin(\omega t)$ and $\cos(\omega t)$ in them. What stands beside these two is a small matrix with four numbers. The large matrix has one of them for each speed, and 0 everywhere else.

</details>

## Theory

### A step of k positions

For one speed, the addition formulas say

$$\begin{aligned} \sin(\omega t + \omega k) &= \sin(\omega t) \cos(\omega k) + \cos(\omega t) \sin(\omega k) \\ \cos(\omega t + \omega k) &= \cos(\omega t) \cos(\omega k) - \sin(\omega t) \sin(\omega k) \end{aligned}$$

As a product with the row $[\sin(\omega t), \cos(\omega t)]$:

$$[\sin(\omega t), \cos(\omega t)] \begin{bmatrix} \cos \omega k & -\sin \omega k \\ \sin \omega k & \cos \omega k \end{bmatrix}$$

The matrix has no $t$ in it. The pair is a point on a circle, and $k$ positions turn it by the angle $\omega k$, wherever it stands.

### Why many speeds

The fastest pair comes round after $2\pi$ positions, so it tells neighbors apart, and cannot tell position 1 from a position a full turn away. The slowest one needs up to $2\pi \cdot 10000$ positions for a turn and tells the beginning of a text from its end. It is like the digits of a number: the last one changes at each step, the first one hardly ever.

## Explanation

The angles are one table, a column of positions times a row of speeds. The sines go into the even columns and the cosines into the odd ones. To test such a table, look at position 0: it has to be 0, 1, 0, 1 and so on.

In `shift_matrix` two index arrays name the columns of the sines and of the cosines. `M[sin, cos] = …` with two arrays writes one number for each pair, so all small matrices are filled at once, without a loop over the speeds.

The row stands on the left of the matrix here, because the positions are rows. If you write the map for a column on the right, you get the transpose, which turns the other way. For $k$ and $-k$ the two matrices are each other's transpose, so a test with only the norm would not notice.

Later models went one step further. Instead of adding the position to the vectors, [RoPE](txf-modern-rope-scaling) turns queries and keys by these same angles. Then the score depends only on the distance of two words.

## Afterwards

<details>
<summary>Why does a transformer need positions at all?</summary>

Attention compares each word with each other word and does not know where they stand. Without positions, a shuffled sentence gives the same vectors in another order.

</details>

<details>
<summary>What does a step of k positions do to a pair of sine and cosine?</summary>

It turns the pair by the angle $\omega k$. The turn is the same at each position, so a linear layer can express it.

</details>

<details>
<summary>What are the many speeds for?</summary>

Fast pairs tell neighbors apart, but they repeat. Slow pairs hardly change from one word to the next, and tell far places apart.

</details>
