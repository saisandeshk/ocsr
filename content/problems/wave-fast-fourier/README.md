---
name: wave-fast-fourier
title: A million times a million, in twenty rounds (the fast Fourier transform)
tags: [fourier, algorithms, complex numbers]
difficulty: Advanced
---

## Statement

To find [the notes in a chord](math-fourier-series-transforms), one compares $N$ measurements with $N$ waves. That is $N^2$ multiplications, for one minute of music far too many. In 1965 a method became known that gets the same numbers with about $N \log_2 N$ steps. Telephones, pictures and the search for planets depend on it. It even multiplies long numbers.

The *discrete Fourier transform* of $x_0, \dots, x_{N-1}$ is

$$y_k = \sum_{n=0}^{N-1} x_n\, w^{kn} \qquad \text{with } w = e^{-2\pi i / N}, \quad k = 0, \dots, N - 1$$

and one gets the $x_n$ back by $x_n = \frac{1}{N} \sum_k y_k\, w^{-kn}$. Write three functions.

- `fast(x)` returns the array of the $y_k$ for an array whose length is a power of two.
- `back(y)` returns the array of the $x_n$.
- `product(p, q)` gets the coefficients of two polynomials as lists of whole numbers, the constant one first. It returns the list of the coefficients of their product, computed with `fast` and `back`, and exact.

### Example

One wave that turns twice in eight points gives a single number that is not 0. Then $(1 + 2x + 3x^2)(4 + 5x)$, and the product of 12345 and 678 from its digits.

```python
import numpy as np
wave = np.exp(2j * np.pi * 2 * np.arange(8) / 8)
print(np.abs(fast(wave)).round(9))
print(np.allclose(back(fast([3, 1, 4, 1])), [3, 1, 4, 1]))
print(product([1, 2, 3], [4, 5]))
digits = product([5, 4, 3, 2, 1], [8, 7, 6])
print(sum(c * 10**k for k, c in enumerate(digits)), 12345 * 678)
```

```text output
[0. 0. 8. 0. 0. 0. 0. 0.]
True
[4, 13, 22, 15]
8369910 8369910
```

### Rules

- `fast` and `back` get lists or arrays with real or complex numbers, of length $1, 2, 4, 8, \dots$, and return arrays of complex numbers.
- `product` returns a list of `int` with `len(p) + len(q) - 1` entries. The two lists are not empty, and may have different lengths. The coefficients lie between $-1000$ and $1000$, and the lists have at most 100,000 of them.
- Do not use `np.fft`, `np.convolve` or their relatives: the tests switch them off.
- `fast` takes less than a second for $2^{17}$ numbers, and `product` less than two for two lists of 50,000.

### Hints

<details>
<summary>Hint 1: even and odd places</summary>

Split the sum into the terms with even $n$ and those with odd $n$. Each half is a transform of half the length. What stands in front of the second one?

</details>

<details>
<summary>Hint 2: the upper half for free</summary>

The two half transforms only give values for $k < \frac{N}{2}$. What happens to each of the two parts if you put $k + \frac{N}{2}$ in place of $k$?

</details>

<details>
<summary>Hint 3: the product of polynomials</summary>

The transform of a list of coefficients is the list of values of the polynomial at $N$ points. Values can be multiplied one by one. How many points do you need to determine the product?

</details>

## Theory

### Two halves make a whole

Let $N$ be even and split the sum by even and odd $n$:

$$y_k = \sum_{m=0}^{N/2-1} x_{2m}\, w^{2km} + w^k \sum_{m=0}^{N/2-1} x_{2m+1}\, w^{2km}$$

As $w^2 = e^{-2\pi i/(N/2)}$, both sums are transforms of half the length. Call them $e_k$ and $o_k$. They repeat after $\frac{N}{2}$ steps, and $w^{N/2} = -1$. So for $k < \frac{N}{2}$

$$y_k = e_k + w^k o_k, \qquad y_{k + N/2} = e_k - w^k o_k$$

Two transforms of half the length and $\frac{N}{2}$ multiplications give the whole. If $C(N)$ is the number of multiplications, then $C(N) = 2\,C(\frac{N}{2}) + \frac{N}{2}$. With $N = 2^r$ there are $r$ rounds with $\frac{N}{2}$ multiplications each, together $\frac{N}{2} \log_2 N$. For $N = 2^{20}$, about a million, these are 10 million, where the definition needs $10^{12}$.

### Why polynomials can be multiplied

Let $P$ be the polynomial with the coefficients $x_n$. Then $y_k = P(w^k)$: the transform lists the values of $P$ at the $N$ points $w^k$. For the product, $(PQ)(w^k) = P(w^k)\, Q(w^k)$, one multiplication for each point. A polynomial with $N$ coefficients is determined by its values at $N$ points, and `back` finds it. So fill both lists with zeros up to a power of two that is at least the number of coefficients of the product, transform them, multiply point by point, and go back.

That `back` undoes `fast` follows from one sum: $\sum_k w^{k(n - m)}$ is $N$ for $n = m$, and otherwise a geometric series with the value $\frac{1 - w^{N(n-m)}}{1 - w^{n-m}} = 0$.

## Explanation

Without the zeros, the end of the product would be added to its beginning, because the powers of $w$ repeat after $N$ steps. That is a common mistake.

The coefficients of the product are whole numbers, and the floats deliver them with a small error. If it is below $\frac{1}{2}$, rounding makes the result exact. For the sizes here, the error is around $10^{-4}$ or smaller. With much larger coefficients one splits them, or computes modulo a prime number, where there are roots of unity too.

James Cooley and John Tukey published the method in 1965. Carl Friedrich Gauss had used it already around 1805, for the orbits of asteroids, but it was printed only after his death and overlooked.

## Afterwards

<details>
<summary>How many steps does the fast Fourier transform need for N numbers?</summary>

About N · log₂ N, in place of N².

</details>

<details>
<summary>What is the idea of the fast Fourier transform?</summary>

Split the numbers into those at even and at odd places. Two transforms of half the length are enough to get both halves of the result, once with plus and once with minus.

</details>

<details>
<summary>How does a Fourier transform multiply polynomials?</summary>

It turns coefficients into values at the roots of unity. The values are multiplied one by one, and the way back gives the coefficients of the product.

</details>
