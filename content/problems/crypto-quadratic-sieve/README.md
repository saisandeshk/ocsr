---
name: crypto-quadratic-sieve
title: Factor a number with twenty digits (the quadratic sieve)
tags: [number theory, cryptography, linear algebra]
difficulty: Mastery
---

## Statement

An RSA key is safe as long as nobody can find the two primes whose product is public. Trying all divisors is hopeless for long numbers, but nobody who attacks a key does that. The key lengths in use today were chosen with an eye on much better methods. This is the one that held the record until the 1990s, and it is still the best one for numbers of up to about 100 digits.

If $x^2 \equiv y^2 \pmod n$, then $n$ divides $(x - y)(x + y)$. For $n = pq$, the greatest common divisor of $x - y$ and $n$ is then $p$ or $q$ in about half of all cases. So one looks for two different squares with the same remainder. For $n = 1649$:

$$41^2 - n = 32 = 2^5 \qquad 43^2 - n = 200 = 2^3 \cdot 5^2$$

Neither is a square, but their product $6400 = 2^8 \cdot 5^2$ is one, since all its exponents are even. So $(41 \cdot 43)^2 \equiv 80^2$, and $\gcd(41 \cdot 43 - 80,\, 1649) = 17$.

The method: choose a list of small primes. Collect many $x$ for which $x^2 - n$ is a product of these primes alone. Then find some of them whose exponents add up to even numbers. Write three functions.

- `smooth(n, primes, start, length)` looks at `length` numbers $x$, from `start` on, and returns the list of those for which $x^2 - n$ is a product of the given primes, in ascending order.
- `even_subsets(rows)` takes $m$ rows of $k$ exponents each, as lists, and returns a list of subsets. A subset is a list of row numbers that is not empty, and in each column, the sum over its rows is even.
- `factor(n, bound)` returns the two primes as a tuple, the smaller one first. It uses the primes up to `bound` that can divide a number $x^2 - n$ at all, collects $x$ from the first one above $\sqrt n$ on, and goes on until a subset leads to the factors.

### Example

First the small numbers from above. Then a product of two primes with ten digits each.

```python
xs = smooth(1649, [2, 5], start=41, length=20)
print(xs, [x * x - 1649 for x in xs])
print(even_subsets([[5, 0], [3, 2], [6, 2]]))
print(factor(1649, bound=5))

n = 54744717694541744161
found = smooth(n, [p for p in range(2, 500) if all(p % q for q in range(2, p))],
               isqrt(n) + 1, 100_000)
print(len(found), "of 100000, the first one with", found[0] ** 2 - n)
print(factor(n, bound=500))
```

```text output
[41, 43, 57] [32, 200, 1600]
[[0, 1], [2]]
(17, 97)
24 of 100000, the first one with 2223535155939
(7159721123, 7646208107)
```

Somebody who tries all odd divisors finds the smaller prime after 3.6 billion divisions.

### Rules

- In `smooth`, `primes` is in ascending order, and $\texttt{start}^2 > n$. A prime can divide a number several times, and all its powers count. The number 1 is a product of no primes and belongs to the result. The list `primes` can contain primes that divide none of the numbers.
- The numbers do not fit into 64 bits. 150,000 numbers $x$ with 300 primes take less than 4 seconds. Dividing each number by each prime is too slow for this.
- `even_subsets` returns one subset for each row that is, modulo 2, a sum of rows before it. This row is the one with the largest number in its subset. So there are $m$ minus the rank modulo 2 of them, and with $m > k$ there is at least one. A row of even numbers is a subset by itself. If several subsets are possible for another row, any will do. The order does not matter, neither that of the subsets nor that in a subset. No row is twice in one.
- $n$ is the product of two different odd primes. `bound` is chosen so that there are enough $x$, more of them than primes. For the 20 digits in the example, `factor` has 15 seconds.

### Hints

<details>
<summary>Hint 1: ask the primes, not the numbers</summary>

For which $x$ is $x^2 - n$ divisible by 7? If $x = 3$ is one of them, what about 10, 17 and 24? Find these $x$ for one round of $p$ numbers, and then go through the whole range in steps of $p$.

NumPy arrays with `dtype=object` hold Python's long numbers. `rest[first::p] //= p` works on them.

</details>

<details>
<summary>Hint 2: powers of a prime</summary>

Whoever wants to divide by 7 once more needs the $x$ for which $x^2 - n$ is divisible by 49. Each of them is one of those for 7, plus a multiple of 7. So there are only 7 candidates for each. How far do the powers have to go?

</details>

<details>
<summary>Hint 3: which rows add up to nothing?</summary>

Only odd or even matters, so a row is one whole number in binary, and adding is `^`. Go through the rows like Gauss: as long as the highest 1 of the new row is also the highest 1 of an earlier one that was kept, add that one. Keep beside each row a second number that remembers which rows went into it. What does it say when the first number becomes 0?

</details>

## Theory

### Why more numbers than primes are enough

With $k$ primes, each $x$ gives a row of $k$ exponents, and modulo 2 this is a vector with $k$ entries, each 0 or 1. More than $k$ such vectors are always dependent. Over the numbers 0 and 1, a dependence is a set of rows with the sum 0. So linear algebra guarantees a square, and nobody has to search for one.

For the $x$ in this set, let $X$ be their product and $Y$ the product of the primes with half of the summed exponents. Then $X^2 \equiv \prod (x^2 - n) = Y^2 \pmod n$.

### Why every second try works

Let $X$ have no common factor with $n = pq$. From $X^2 \equiv Y^2$ follows $X \equiv \pm Y$ modulo $p$, and $X \equiv \pm Y$ modulo $q$. Four pairs of signs are possible. If the two signs are equal, the greatest common divisor is $n$ or 1 and tells nothing. If they differ, it is $p$ or $q$. Nothing in the method prefers one of the four cases, so one expects half of the subsets to work. With ten of them, the chance to be left without a factor is about one in a thousand.

### How large should the bound be?

With few primes, one needs few $x$, but they are rare. With many primes they are common, but one needs many, and the table grows. The best choice in between leads to a time of about

$$e^{\sqrt{\ln n \, \ln \ln n}}$$

This grows more slowly than any power of $n$, and faster than any power of the number of digits. For the number in the example it is about 500,000. The square root of $n$ is 7 billion.

## Explanation

The sieve is what makes it fast. For the prime $p$, there are two $x$ in each stretch of $p$ numbers, or none. So the work for one prime is $2/p$ of the range, and for all primes together only a few passes over it. Whoever tests each $x$ on its own spends most of the time on numbers that lead nowhere.

Half of the primes drop out at once: $p$ can divide $x^2 - n$ only if $n$ is a square modulo $p$. In `factor`, they would only make the rows longer.

The usual mistake is to forget the powers. The numbers 32 and 200 then look as if something were left over. Nothing breaks, but most of the good $x$ are lost, and the program seems to hang.

Real programs subtract rounded logarithms instead of dividing, in arrays of bytes. They also use many polynomials instead of $x^2 - n$ alone, so that the values stay small. Here they grow with each step away from $\sqrt n$, and good $x$ get rarer.

In 1994, a number with 129 digits was factored in this way, with the help of 600 volunteers and their computers, 17 years after it had been published as a challenge. For larger numbers, the *number field sieve* is faster. With it, a number of 250 digits fell in 2020. A key with 2,048 bits has 617 digits. [Shor's method](quantum-shor) looks for squares with equal remainders as well, in a very different way.

## Afterwards

<details>
<summary>How do two squares with the same remainder modulo n lead to a factor?</summary>

n divides (x − y)(x + y). If it divides neither of the two alone, its factors are spread over both, and the greatest common divisor of x − y and n is one of them.

</details>

<details>
<summary>What is linear algebra good for in the quadratic sieve?</summary>

It finds numbers whose product is a square. Each number gives a row of exponents modulo 2, and with more rows than primes, some rows always add up to zero.

</details>

<details>
<summary>Why is a sieve faster than testing each number?</summary>

If p divides the value at x, it also divides the one at x + p, x + 2p and so on. So one visits only the places where there is something to divide.

</details>
