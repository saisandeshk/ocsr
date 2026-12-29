---
name: quantum-shor
title: Factor a number by finding a period (Shor's algorithm)
tags: [quantum computing, number theory, fourier transform]
difficulty: Mastery
---

## Statement

It takes a moment to multiply two large prime numbers, and nobody knows a fast way back. Much of the encryption on the internet relies on that. In 1994 Peter Shor showed that a quantum computer would find the way back fast. The quantum part does one thing: it finds after how many steps a sequence repeats. All the rest is ordinary arithmetic. For small numbers you can simulate the quantum part.

Take a number $a$ that has no common factor with $N$. The powers $a^0, a^1, a^2, \dots$ modulo $N$ repeat with a period $r$, the smallest $r > 0$ with $a^r \equiv 1$. The quantum computer has $Q = 2^t$ amplitudes for the exponents $x$. It computes $a^x \bmod N$ for all $x$ at the same time, applies a Fourier transform to the exponents, and measures a number $y$, with the probability

$$P(y) = \sum_{v} \left| \frac{1}{Q} \sum_{x\,:\; a^x \bmod N \,=\, v} e^{2\pi i\, x y / Q} \right|^2$$

The outer sum goes over all values $v$ that occur, the inner one over the $x$ from 0 to $Q - 1$ that have this value. This $P$ is large only where $y/Q$ is close to a fraction $s/r$. Write three functions.

- `distribution(a, N, t)`: the array of all $2^t$ probabilities $P(y)$.
- `guess_period(y, t, N)`: the denominator of the fraction that is closest to $y/2^t$ among all with a denominator below $N$, in lowest terms.
- `factor(N, a, rng)`: two factors of $N$ as a tuple, the smaller one first, or `None` if this $a$ does not lead to any. It takes the smallest $t$ with $2^t \ge N^2$ and goes on like this:
    1. Draw $y$ with the probabilities $P$ and make a guess $q$ from it, again and again, until $a^q \equiv 1 \pmod N$.
    2. As long as $q$ is even and $a^{q/2} \equiv 1$, replace $q$ by $q/2$.
    3. If $q$ is odd, or if $a^{q/2} \equiv -1$, the answer is `None`. Otherwise the factors are the greatest common divisors of $N$ with $a^{q/2} - 1$ and with $a^{q/2} + 1$.

### Example

The powers of 2 modulo 21 are 1, 2, 4, 8, 16, 11, and then 1 again. So the period is 6. Here are the six most probable results of a measurement and the guess that each one leads to.

```python
P = distribution(2, 21, 9)
for y in sorted(np.argsort(P)[-6:]):
    print(f"{y:3} {P[y]:.3f} {y / 512:.4f} {guess_period(y, 9, 21)}")
rng = np.random.default_rng(0)
print([factor(N, a, rng) for N, a in ((21, 2), (91, 2), (21, 4), (15, 14))])
```

```text output
  0 0.167 0.0000 1
 85 0.114 0.1660 6
171 0.114 0.3340 3
256 0.167 0.5000 2
341 0.114 0.6660 3
427 0.114 0.8340 6
[(3, 7), (7, 13), None, None]
```

The fractions are 0, 1/6, 1/3, 1/2, 2/3 and 5/6. If $s$ and $r$ have a common factor, the guess is too small, and one measures again.

### Rules

- $a$ and $N$ have no common factor, $1 < a < N$, and $N$ is at most 100 in the tests of `factor`.
- `factor` draws one number at a time, with `rng.choice(2**t, p=P)`, and uses nothing else of `rng`. Divide `P` by its sum before, so that rounding does not make `choice` refuse it.
- `guess_period` returns a Python `int`. For $y = 0$ it is 1.
- The product of the two factors is $N$ for each odd $N$ whose factors are two different prime numbers. Only such $N$ are used for `factor`.
- No loop may search for the period or for the factors. They have to come from the measurements.

### Hints

<details>
<summary>Hint 1: one Fourier transform for each value</summary>

Take a row with a 1 at each $x$ whose power is $v$, and a 0 everywhere else. `np.fft.fft` computes the inner sum for all $y$ at once. It has a minus in the exponent. Does that change the absolute value of a sum of ones and zeros times $e^{\dots}$?

</details>

<details>
<summary>Hint 2: the closest fraction</summary>

`fractions.Fraction` has a method that finds the closest fraction with a limited denominator. The limit is included.

</details>

<details>
<summary>Hint 3: powers modulo N</summary>

`pow(a, x, N)` is fast for any `x`. What does "$\equiv -1$" look like for a number from 0 to $N - 1$?

</details>

## Theory

### From the period to the factors

If $r$ is even, let $b = a^{r/2}$. Then $b^2 \equiv 1$, so $N$ divides $b^2 - 1 = (b - 1)(b + 1)$. It does not divide $b - 1$, because $r$ is the *smallest* period. If it does not divide $b + 1$ either, then its prime factors are spread over the two brackets, and the greatest common divisors find them. For an odd $N$ with at least two different prime factors, at least half of all $a$ work.

### Why the measurement shows the period

The exponents with the same value $v$ are $x_0, x_0 + r, x_0 + 2r, \dots$ The inner sum adds up the numbers $e^{2\pi i\, y r j / Q}$ for $j = 0, 1, 2, \dots$, apart from a common factor. If $yr/Q$ is close to a whole number $s$, they all point in almost the same direction and add up. Otherwise they point everywhere and cancel. So $P(y)$ is large for $y/Q \approx s/r$, whatever $x_0$ is.

### Why the guess is right

For each $s$, one $y$ is at a distance of at most $\frac12$ from $sQ/r$. For it,

$$\left| \frac{y}{Q} - \frac{s}{r} \right| \le \frac{1}{2Q} \le \frac{1}{2N^2}$$

Two different fractions with denominators below $N$ are more than $1/N^2$ apart. So no other one is as close as $s/r$, and the closest fraction is $s/r$ in lowest terms. If $s$ and $r$ have no common factor, its denominator is $r$. Those $y$ come up often enough: each has a probability of about $\frac{4}{\pi^2 r}$ or more.

## Explanation

The simulation shows what the quantum computer does, and what it costs without one. The array has $N^2$ entries or more. For a number with 2,048 bits, that is $2^{4096}$. A quantum computer that works as described here has 4,096 qubits for the exponent and some more for the powers. The Fourier transform is a circuit of a few million gates, and most of the work is in the powers modulo $N$.

It does not "try all factors at once". It holds all powers at once, but one measurement gives a single number. The Fourier transform makes the amplitudes of useless numbers cancel. This works because the sequence is periodic. [Grover's search](quantum-grover) needs no structure, and gains only a square root.

Step 2 is there for a rare case. An unlucky $y$ between the peaks can lead to a multiple of the period. It passes the test $a^q \equiv 1$, too. Halving it gives the same factors in the end.

Real quantum computers have run simplified versions of the circuit for 15 and 21. For the numbers that are in use, one needs qubits whose errors are corrected all the time, and that means far more of them than exist today. The first standards for encryption that does not depend on factoring were published in 2024.

## Afterwards

<details>
<summary>Which part of Shor's algorithm needs a quantum computer?</summary>

Finding the period of the powers of a modulo N. How the factors follow from the period is ordinary arithmetic.

</details>

<details>
<summary>How do the factors follow from an even period r?</summary>

The number b = a^(r/2) fulfills b² ≡ 1. If b is not −1 modulo N, the greatest common divisors of N with b − 1 and b + 1 are factors.

</details>

<details>
<summary>What does the Fourier transform do for the measurement?</summary>

It makes the amplitudes cancel, except near the multiples of Q/r. So a measured number is close to such a multiple and gives away r.

</details>
