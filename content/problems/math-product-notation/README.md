---
name: math-product-notation
title: A product that no float can hold
tags: [math, products, floating-point]
difficulty: Beginner
---

## Statement

How likely is a text of 400 words, if each word had a chance of one in ten? The answer is a product, which mathematics writes with a $\prod$ as it writes a sum with a $\sum$:

$$\prod_{k=1}^{n} p_k = p_1 \cdot p_2 \cdots p_n$$

It is $10^{-400}$. A float ends at about $10^{-324}$, so `math.prod` returns 0, and every other text of this length gets the same 0. Large products have the same trouble on the other side, where floats end at about $10^{308}$.

The way out is to write numbers as one does by hand, $m \cdot 10^{e}$, and to keep the two parts apart: $m$ stays between 1 and 10, and $e$ is a whole number that can become as large as it likes.

Write `scientific_product(factors)`. It returns the product of a list of numbers as the pair `(m, e)`, a `float` and an `int`, so that the product is $m \cdot 10^{e}$ and $1 \le |m| < 10$.

### Example

Two thousand tosses of a coin that all come out as foretold, and the number of orders of a pack of 52 cards.

```python
import math

print(math.prod([0.5] * 2000))
for factors in ([0.5] * 2000, range(1, 53)):
    m, e = scientific_product(factors)
    print(f"{m:.6f} * 10^{e}")
```

```text output
0.0
8.709810 * 10^-603
8.065818 * 10^67
```

### Rules

- The product of no factors at all is 1, so the result is `(1.0, 0)`.
- If a factor is 0, the result is `(0.0, 0)`.
- Factors may be negative, and then the sign is that of $m$.
- Each factor is 0, or its absolute value lies between `1e-300` and `1e300`.
- The tests compare the number $m \cdot 10^e$, and a relative error of `1e-9` is allowed.

### Hints

<details>
<summary>Hint 1: put it in order after each step</summary>

Multiply $m$ by the next factor. It may now be 35, or 0.02. What do you do to $m$ and to $e$ so that $m$ is between 1 and 10 again and the product stays the same?

</details>

<details>
<summary>Hint 2: the start and the end of the loop</summary>

From which value must a product start, so that the first factor is not changed? And what happens in your loop if $m$ is 0?

</details>

## Theory

### A sum of logarithms does the same

The logarithm turns a product into a sum:

$$\log \prod_k p_k = \sum_k \log p_k$$

A sum of 400 numbers of a moderate size is no trouble for a float. That is why the log-likelihood and not the likelihood stands in every program that fits a model. The pair $(m, e)$ is closely related: $e$ is the whole part of the logarithm to the base 10, and $m$ holds the rest.

### Why the empty product is 1

A product over ten factors is the one over the first four times the one over the last six. The same should hold for all and none. So "none" has to be the number that changes nothing in a multiplication. For a sum, that is 0.

## Explanation

A float itself is such a pair, with 2 in place of 10: 53 bits for $m$ and 11 for the exponent. The 11 bits are the ones that ran out. Here the exponent is a Python `int`, which has no limit.

`while` and not `if`: a factor of `1e-200` moves the point by two hundred places at once.

With logarithms, one has to take care of the sign and of 0, which has none, and of the last step: `10 ** (s - floor(s))` can come out as exactly `10.0` when the sum lies a hair below a whole number.

PyTorch and other libraries take the logarithm for such products. Probabilities are compared and multiplied, and both work as well with logarithms: larger stays larger, and times becomes plus.

## Afterwards

<details>
<summary>Why does nobody multiply the probabilities of a long text?</summary>

The product soon lies below the smallest float and becomes 0. One adds up their logarithms.

</details>

<details>
<summary>What is a product without any factors?</summary>

1, the number that changes nothing when it is multiplied.

</details>
