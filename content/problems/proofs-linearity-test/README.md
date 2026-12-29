---
name: proofs-linearity-test
title: Judge a table of a million bits by reading three (linearity testing)
tags: [randomness, verification, codes]
difficulty: Advanced
---

## Statement

A proof is usually read from the first line to the last. Can one write it so that a few random letters are enough to judge it? One can, and this is the first building block: a way to write down a few bits so that every damage shows, wherever one looks.

The message is a number $s$ with $n$ bits. It is written as a table with $2^n$ entries, one for each number $x$ from 0 to $2^n - 1$:

$$f(x) = s_0 x_0 + s_1 x_1 + \dots + s_{n-1} x_{n-1} \pmod 2$$

where $s_i$ and $x_i$ are the bits of $s$ and $x$. Such a table is *linear*: for all $x$ and $y$, $f(x) + f(y) = f(x \oplus y)$, where $\oplus$ combines the bits of two numbers with XOR, in Python `x ^ y`.

Now somebody hands you a table. Is it linear, or close to it? And what should stand at a place, if that very place may be damaged? Write

- `table(s, n)`: the array of the $2^n$ values $f(x)$, each 0 or 1.
- `failures(f, rounds, rng)`: draws `rounds` pairs $(x, y)$ and returns the share of them (a float) for which $f(x) + f(y) \ne f(x \oplus y)$ modulo 2. The pairs come from one call, `x, y = rng.integers(len(f), size=(2, rounds))`.
- `read(f, x, rounds, rng)`: what should stand at place $x$, without trusting the entry there. For each $r$ from `rng.integers(len(f), size=rounds)`, the value $f(x \oplus r) + f(r)$ modulo 2 is one vote. The result is the value with more votes.

`distance(f)` is given. It reads the whole table and returns the share of entries in which `f` differs from the nearest linear table.

### Example

A table with a million entries. Then the same with every tenth entry flipped at random, and with a flipped entry at place 12345. At the end a table of random bits.

```python
rng = np.random.default_rng(1)
f = table(0b1011_0000_1110_0101_0011, 20)
damaged = f ^ (rng.random(len(f)) < 0.1)
damaged[12345] = 1 - f[12345]
noise = rng.integers(2, size=len(f))
for t in (f, damaged, noise):
    print(round(distance(t), 3), round(failures(t, 10_000, rng), 3))
print(f[12345], damaged[12345], read(damaged, 12345, 25, rng))
```

```text output
0.0 0.0
0.1 0.249
0.497 0.504
0 1 0
```

The second column is found by looking at 30,000 entries at most, and it is never far below the first one, which needs all of them. The last line shows a wrong entry that is read right.

### Rules

- The length of `f` is a power of 2, and its entries are the whole numbers 0 and 1.
- `rounds` is odd for `read`, so there is no tie. Its result is a Python `int`, 0 or 1.
- `failures` and `read` look only at the entries that their draws lead to, and they do not call `distance`.
- `f` is not changed.

### Hints

<details>
<summary>Hint 1: the sum of the common bits</summary>

$s_i x_i$ is 1 exactly where both numbers have a 1. `s & x` keeps these bits. `np.bitwise_count` counts the ones of each number in an array. What is left to do?

</details>

<details>
<summary>Hint 2: all rounds at once</summary>

`f[x]` with an array of places gives an array of entries. `x ^ y` works on whole arrays as well. A sum modulo 2 of bits is again an XOR.

</details>

## Theory

### Few failures mean a small distance

Let $\delta$ be the share of entries in which $f$ differs from the nearest linear table. Then the test fails with a probability of *at least* $\delta$. So a table that hardly ever fails is almost linear, however it was made.

To see it, write $+1$ for the bit 0 and $-1$ for the bit 1: $F(x) = (-1)^{f(x)}$. Do the same for each linear table, $\chi_s(x) = (-1)^{s \cdot x}$. These $2^n$ functions are perpendicular to each other, and $F$ is a combination of them:

$$F = \sum_s c_s\, \chi_s \qquad c_s = \operatorname{mean}_x F(x)\,\chi_s(x) = 1 - 2\,\operatorname{dist}(f, s) \qquad \sum_s c_s^2 = 1$$

So the largest $c_s$ belongs to the nearest linear table, and it is $1 - 2\delta$. The test passes if $F(x)F(y)F(x \oplus y) = 1$. If one puts the combination in for all three and takes the mean over $x$ and $y$, only the terms with the same $s$ in all three places remain:

$$\operatorname{mean}_{x,y} F(x)F(y)F(x \oplus y) = \sum_s c_s^3 \;\le\; \max_s c_s \cdot \sum_s c_s^2 = 1 - 2\delta$$

The mean of a number that is $1$ or $-1$ is one minus twice the probability of $-1$. Hence the test fails with probability $\frac{1}{2}\big(1 - \sum_s c_s^3\big) \ge \delta$.

For small random damage the test does better: it fails if one or all three of the entries are wrong, $3\delta(1-\delta)^2 + \delta^3$. For $\delta = 0.1$ that is 0.244.

### Why a damaged place can still be read

Take any $x$. The two places $x \oplus r$ and $r$ are both random, each one for itself, so each is damaged with probability $\delta$. At least one of them is with probability at most $2\delta$. If neither is, the vote is $f(x \oplus r) + f(r) = f(x)$ of the undamaged table. As long as $\delta < 1/4$, more than half of the votes are right on average, and with more votes the majority is as certain as one wants.

This holds for *each* $x$, also for one that somebody has damaged on purpose. A look at the entry itself would be wrong there every time.

## Explanation

Everything is an XOR: the sum of bits, the sum of places, the damage. That makes each function two lines long.

The table is wasteful: 20 bits become a million. In return, one can check it with three looks and read any sum of the message's bits with two. The proof that every solution of a problem in NP can be written so that a constant number of random looks is enough (the PCP theorem) uses this table for small pieces, and thriftier codes around it.

A frequent mistake is to use the entry `f[x]` itself in `read`. Another one is to take an $r$ that depends on $x$: then the damage could be waiting there. And note what the test does not say. A table in which every entry of a linear one is flipped, $f(x) = s \cdot x + 1$, fails in every round, although it looks very regular. It is not linear: a linear table has a 0 at place 0.

## Afterwards

<details>
<summary>How do you test with three looks whether a table of bits is linear?</summary>

Draw x and y at random and compare f(x) + f(y) with f(x ⊕ y). The share of failures is at least the distance to the nearest linear table.

</details>

<details>
<summary>How do you read a place that may be damaged?</summary>

Read two random places whose XOR is x, and add them. Repeat it with other pairs and take the majority.

</details>

<details>
<summary>Why does it not matter who has damaged the table, or where?</summary>

Each place that is looked at is random for itself. Whoever made the damage does not know where you will look.

</details>
