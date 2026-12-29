---
name: algorithms-exact-product
title: Multiply numbers with 100,000 digits, and get every digit right (NTT)
tags: [fourier transform, number theory, convolution]
difficulty: Mastery
---

## Statement

Multiplying two numbers as in school takes $n^2$ steps, 10 billion for 100,000 digits. The digits of a product come from a *convolution*, $c_k = \sum_{i + j = k} a_i b_j$, and a Fourier transform computes it in about $n \log n$ steps. But the usual transform works with sines and cosines, which are rounded. The sums here can be large, and a rounded sum gives a wrong digit. There is a transform that never rounds. It takes the same steps, and it computes modulo a prime number.

Let $n$ be a power of 2 and $p$ a prime such that $n$ divides $p - 1$. Then there is a number $w$ whose powers $w^0, w^1, \dots, w^{n-1}$ modulo $p$ are all different, and $w^n \equiv 1$. It plays the role of $e^{-2\pi i / n}$. The transform of $a_0, \dots, a_{n-1}$ is

$$A_k = \sum_{j=0}^{n-1} a_j\, w^{jk} \bmod p$$

Write four functions. Arrays have the type `int64`.

- `transform(a, w, p)` returns the array $A$, for an array `a` of length $n$ with numbers from 0 to $p - 1$, in about $n \log n$ steps.
- `convolve_mod(a, b, p)` returns the convolution of two arrays modulo `p`. It has the length `len(a) + len(b) - 1`. The primes come from the given list `PRIMES`. For each of them $2^{23}$ divides $p - 1$, and the powers of 3 modulo $p$ run through all numbers from 1 to $p - 1$.
- `convolve(a, b)` returns the exact convolution of two lists of integers, as a list of Python integers.
- `multiply(x, y)` returns the product of two numbers. All three are strings of decimal digits.

### Example

A transform by hand modulo 17, where the powers of 4 are 1, 4, 16, 13. Then a small convolution, exact and with floating-point numbers. At the end a product with 200,000 digits.

```python
print(transform(np.array([1, 2, 3, 4]), 4, 17))

a, b = [10**9 + 7, -3, 10**9], [10**9 + 9, 5]
print(convolve(a, b))
rounded = np.fft.irfft(np.fft.rfft(a, 8) * np.fft.rfft(b, 8), 8)[:4]
print([round(x) for x in rounded])

product = multiply("7" * 100_000, "3" * 100_000)
print(len(product), product[:20], product[-20:])
```

```text output
[10  7 15  6]
[1000000016000000063, 2000000008, 1000000008999999985, 5000000000]
[1000000016000000000, 1999999983, 1000000009000000000, 5000000008]
200000 25925925925925925925 40740740740740740741
```

### Rules

- `n` can be 1. The inputs of all functions stay as they are. `a` and `b` have at least one element, and `len(a) + len(b)` is at most $2^{22}$.
- In `convolve` the numbers can be negative and have any size, as long as each number in the result is smaller in absolute value than half of the product of the three primes, about $3.9 \cdot 10^{25}$.
- `multiply` gets numbers without a sign and without leading zeros, except for `"0"` itself, and returns one like that. Python refuses to turn a string of more than 4,300 digits into an integer or back. So take the strings apart.
- Two numbers with 100,000 digits must not take more than a few seconds. Python loops over all butterflies of the transform are too slow, so work with whole arrays.

### Hints

<details>
<summary>Hint 1: even and odd places</summary>

Split $A_k$ into the sum over the even $j$ and the one over the odd $j$. Each is a transform of half the length, with $w^2$ in place of $w$. What is $w^{n/2}$ modulo $p$, and what does that say about $A_k$ and $A_{k + n/2}$?

</details>

<details>
<summary>Hint 2: without a recursion down to single numbers</summary>

Recursion makes many tiny arrays, and NumPy is slow with these. Write `a` as a matrix with one row and halve the number of columns again and again: `X[:, :half]` are the even places of each small problem, and `X[:, half:]` the odd ones. The results become new rows.

</details>

<details>
<summary>Hint 3: more than one prime</summary>

The result modulo $p$ is not the result, if it can be larger than $p$. Compute it modulo three primes. There is exactly one number below their product with these three remainders, and the Chinese remainder theorem gives it. How do you get negative numbers back?

</details>

## Theory

### Why it can be undone

In $\sum_k A_k w^{-km}$, the number $a_j$ stands with the factor $\sum_k w^{k(j-m)}$. For $j = m$ this is $n$. Otherwise let $q = w^{j-m}$, which is not 1, while $q^n \equiv 1$. The sum $1 + q + \dots + q^{n-1}$ multiplied by $q - 1$ is $q^n - 1 \equiv 0$, and modulo a prime a product is 0 only if one factor is 0. So the sum is 0. The transform with $w^{-1}$ in place of $w$ therefore gives $n$ times the original numbers.

Nothing in this uses that $w$ is a complex number. Any arithmetic in which one can divide will do, if it has a suitable $w$.

### Why a product becomes a convolution

$A_k B_k = \sum_{i, j} a_i b_j w^{(i + j)k}$ is the transform of the convolution, as long as $i + j$ stays below $n$. If it does not, $w^n = 1$ carries the term around to the beginning. So the arrays are filled up with zeros until all of the result has room.

## Explanation

The floating-point version is wrong from about the 16th digit on, since a number of the type `float64` has no more. For many uses, like filtering sound, that does not matter. For a product it does: one wrong unit and all digits are in doubt. One can also use small pieces, such that the sums stay below $10^{15}$, and live with the risk. Here there is no risk to estimate.

The primes were chosen such that $p < 2^{30}$. Then a product of two remainders fits into 64 bits. With larger primes, NumPy would overflow without a word.

`multiply` cuts the numbers into groups of digits. With groups of four digits, a sum has at most 25,000 terms below $10^8$, so all sums stay below $3 \cdot 10^{12}$. The last step is the carry, which every pupil knows, with 10,000 in place of 10.

Python itself uses neither this nor the method from school for long numbers. It uses the one by Karatsuba, which takes about $n^{1.58}$ steps. Libraries for very long numbers switch to a transform at some ten thousand digits or later. The record computations of $\pi$, with more than 100 trillion digits, rest on transforms, and so do modern methods of encryption that compute with polynomials.

## Afterwards

<details>
<summary>What does a number theoretic transform have in place of the complex roots of unity?</summary>

A number w modulo a prime p whose powers up to n are all different and for which the n-th power is 1. It exists if n divides p − 1.

</details>

<details>
<summary>Why is the convolution computed modulo several primes?</summary>

Modulo one prime you only get the remainder. If the true value can be larger, several remainders together determine it, by the Chinese remainder theorem.

</details>

<details>
<summary>Why are the arrays filled up with zeros before the transform?</summary>

The product of two transforms belongs to a convolution that runs in a circle. With enough zeros, nothing is carried around to the beginning.

</details>
