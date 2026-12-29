---
name: proofs-freivalds
title: Check a product without computing it (Freivalds' algorithm)
tags: [randomness, verification, matrices]
difficulty: Intermediate
---

## Statement

A strange computer says that it has multiplied two large matrices, $C = A \cdot B$. Do you believe it? To compute the product again costs as much as the work itself, about $n^3$ multiplications. There is a check that needs only $3n^2$ of them, and it is wrong as rarely as you like.

Draw a random vector $r$ and compare

$$A\,(B\,r) \quad\text{with}\quad C\,r \pmod p$$

If $C$ is the product, both sides are equal for every $r$. If it is not, a random $r$ shows it with a probability of at least $1 - 1/p$. All numbers are taken modulo a prime number $p$, so everything is exact, with no rounding.

Write `check_product(A, B, C, p, rounds, rng)`. The shapes are `(n, m)`, `(m, k)` and `(n, k)`, with whole numbers of type `int64`. The result is `False` if one of the rounds has shown a difference, and otherwise `True`. In each round, `rng.integers(p, size=k)` gives the vector.

### Example

Two matrices of 300 by 300, and a product in which a single entry of 90,000 is wrong by 1. How often is it accepted in 2,000 tries, with a small and a large prime number, and with several rounds?

```python
rng = np.random.default_rng(0)
A, B = rng.integers(0, 50, size=(2, 300, 300))
C = A @ B
wrong = C.copy()
wrong[17, 230] += 1
for p, rounds in ((2, 1), (2, 5), (101, 1), (1048573, 1)):
    tries = [check_product(A, B, wrong, p, rounds, rng) for _ in range(2000)]
    print(p, rounds, sum(tries), check_product(A, B, C, p, rounds, rng))
```

```text output
2 1 1044 True
2 5 64 True
101 1 18 True
1048573 1 0 True
```

About one half, one in 32, one in 101 and none. The right product always passes.

### Rules

- "Equal" means equal modulo $p$. A `C` that differs from the product only by multiples of $p$ is accepted.
- $p$ is a prime number below $2^{20}$, and no side is longer than 4,096. The entries can be any numbers of type `int64`, also negative ones. No sum may overflow: that would make a right product look wrong.
- As soon as a round shows a difference, no further vector is drawn.
- The product `A @ B` is not computed. The matrices are not changed.
- The result is a `bool` of Python.

### Hints

<details>
<summary>Hint 1: where the brackets stand</summary>

$(A B)\,r$ and $A\,(B r)$ are the same vector. How many multiplications does each of them need?

</details>

<details>
<summary>Hint 2: how large does a sum get?</summary>

If all entries and the vector are below $2^{20}$, a sum of 4,096 products stays below $2^{52}$. What has to be done with the matrices before the first product, and what with $B r$ before the second one?

</details>

## Theory

### How often is a wrong product accepted?

Let $D = AB - C$, taken modulo $p$. A wrong product is accepted if $D\,r = 0$. Since $D$ is not zero, some entry $D_{ij}$ is not. Look at row $i$ alone:

$$D_{ij}\, r_j = -\sum_{l \ne j} D_{il}\, r_l$$

Suppose that all numbers of $r$ but $r_j$ have been drawn. Then the right side is fixed. Because $p$ is prime, exactly one value of $r_j$ fulfills the equation. It is drawn with probability $1/p$. So the row says "zero" with probability $1/p$, and all rows together at most as often.

With independent rounds, the probabilities are multiplied: $p^{-t}$ after $t$ rounds. For $p = 2$ and 40 rounds, that is one in a million millions.

### More mistakes, better chances

If only one row is wrong, or if all wrong rows are multiples of one another, the probability is exactly $1/p$. In general it is $p^{-\rho}$, where $\rho$ is the rank of $D$ modulo $p$. So a product that is wrong everywhere in a random way is found at once. The worst case is a single wrong entry, and even that one is found.

## Explanation

The mistake that this problem invites is an overflow. The program works for small numbers. With entries near $2^{62}$ the sums wrap around at $2^{64}$, which is no multiple of $p$, and right products are rejected. So reduce first, and after each product again. Since the answer is computed modulo $p$, nothing is lost. In Python, `%` with a positive $p$ gives a result from 0 to $p - 1$ for negative numbers too.

The check errs on one side only. `False` is certain: there is an $r$ that proves it. `True` means "probably", and the probability is known. It is a probability over the draws of the *checker*, and holds for every wrong $C$, even one that was made by somebody who wants to deceive you. They must not know $r$ before they give you $C$.

With floating-point numbers, the two sides differ by rounding even if all is right, and one has to compare with a tolerance. Then small mistakes can hide below it.

That one can check a result with less work than it takes to compute it is the idea of this whole field. [The sum-check protocol](proofs-sumcheck) does it for a sum with exponentially many terms.

## Afterwards

<details>
<summary>How do you check a matrix product with about n² multiplications?</summary>

Multiply both sides with a random vector: A(Br) and Cr. Three products of a matrix with a vector are enough.

</details>

<details>
<summary>Why is a wrong product found with probability at least 1 - 1/p?</summary>

Some entry of the difference is not zero. Once all other random numbers are fixed, exactly one of the p values of the last one hides it.

</details>

<details>
<summary>The check says "wrong". How sure is that? And if it says "right"?</summary>

"Wrong" is certain. "Right" has a probability of error of at most p to the power of minus the number of rounds.

</details>
