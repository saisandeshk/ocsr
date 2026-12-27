---
name: numpy-matrix-multiplication
title: Where the brackets go
tags: [math, linear-algebra, performance]
difficulty: Beginner
---

## Statement

For a product of three matrices, $(AB)C$ and $A(BC)$ are the same matrix. The way there can differ by a factor of a thousand. A product of a matrix $(M, K)$ with a matrix $(K, N)$ takes $M \cdot K \cdot N$ multiplications: there are $M \cdot N$ entries, and each is a sum of $K$ products.

Write two functions.

`costs(A, B, C)` returns the numbers of multiplications of both ways as a pair of `int`: first for $(AB)C$, then for $A(BC)$. It looks only at the shapes.

`product_of_three(A, B, C)` returns $ABC$, computed in the cheaper way.

### Example

A layer of a network is a matrix of $4096 \times 4096$. To adapt it, *LoRA* adds the product of two thin ones, $(4096, 8)$ and $(8, 4096)$. With the brackets in the right place, sending one vector through them costs 65,000 multiplications and not 151 million.

```python
A, B, x = np.ones((4096, 8)), np.ones((8, 4096)), np.ones((4096, 1))
print(costs(A, B, x))
print(product_of_three(A, B, x).shape)
```

```text output
(150994944, 65536)
(4096, 1)
```

### Rules

- The shapes are $(M, K)$, $(K, L)$ and $(L, N)$, and they always fit.
- If both ways cost the same, take $(AB)C$.
- `@` is allowed. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: two products each time</summary>

Take $(AB)C$. Which shape does $AB$ have? So what do the first and the second product cost?

</details>

<details>
<summary>Hint 2: then compare</summary>

For $A(BC)$, the product $BC$ comes first. Write down both sums. Which lengths stand in all of their terms?

</details>

## Theory

### The thin place decides

The two ways cost

$$(AB)C:\ MKL + MLN \qquad\qquad A(BC):\ KLN + MKN$$

What hurts is a large result in the middle. In the example, $AB$ has 16 million entries, although it holds nothing that the two thin matrices with their 65,000 entries do not say. $BC$ has 8 entries.

### Why the result is the same

Both ways add up the same products, $\sum_k \sum_l a_{mk}\, b_{kl}\, c_{ln}$, in another order. For exact numbers this makes no difference. With floats, the last digits can differ.

## Explanation

Python reads `A @ B @ C` from left to right, so it always computes $(AB)C$. If a vector stands at the right end, that is the wrong order, and nothing in the result tells. The program is slow, or runs out of memory. A vector at the left end is fine.

This is why backpropagation goes from the back to the front. The chain rule gives a product of matrices, one for each layer, with the gradient of the loss at one end. The loss is a single number, so at this end stands a vector. Starting there, every step is a matrix times a vector. Starting at the other end, every step would be a matrix times a matrix.

For longer chains, the number of ways grows quickly. `np.linalg.multi_dot` finds the cheapest one before it multiplies.

## Afterwards

<details>
<summary>How many multiplications does a product of $(M, K)$ with $(K, N)$ take?</summary>

$M \cdot K \cdot N$: a sum of $K$ products for each of the $M \cdot N$ entries.

</details>

<details>
<summary>How should one compute $A B x$ with a vector $x$?</summary>

As $A(Bx)$. Then every step is a matrix times a vector, and the large matrix $AB$ is never built.

</details>

<details>
<summary>In which order does Python compute `A @ B @ C`?</summary>

From left to right, $(AB)C$, whatever that costs.

</details>
