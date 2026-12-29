---
name: numbers-root-as-fractions
title: The best fractions for a root, and a riddle with ten-digit numbers (continued fractions)
tags: [math, number theory, irrational numbers]
difficulty: Advanced
---

## Statement

$\sqrt{2}$ is no fraction, but some fractions come very close: $\frac{7}{5}$, $\frac{17}{12}$, $\frac{99}{70}$. A sheet of A4 paper is 297 by 210 mm, and that is the last one of them. How does one find the best ones for any root? Take the whole part away, turn the rest upside down, and begin again:

$$\sqrt{2} = 1 + \cfrac{1}{2 + \cfrac{1}{2 + \cfrac{1}{2 + \cdots}}}$$

The whole parts $1, 2, 2, 2, \dots$ are the *terms* $a_0, a_1, a_2, \dots$ of the continued fraction. If you stop after some of them, you have a fraction, and no fraction with a smaller denominator comes closer.

For $\sqrt{n}$ the terms can be computed with whole numbers alone. What is turned upside down always has the form $\frac{\sqrt n + m}{d}$. Begin with $m_0 = 0$, $d_0 = 1$, and let $a_0$ be the whole part of $\sqrt n$. Then

$$m_{k+1} = d_k a_k - m_k, \qquad d_{k+1} = \frac{n - m_{k+1}^2}{d_k}, \qquad a_{k+1} = \left\lfloor \frac{a_0 + m_{k+1}}{d_{k+1}} \right\rfloor$$

Write three functions. `n` is a whole number that is no square.

- `terms(n, count)` returns the first `count` terms for $\sqrt n$ as a list.
- `fractions_of(terms)` returns a list with as many fractions, as tuples $(p, q)$. The $k$-th one is what you have when you stop after $a_k$, in lowest terms.
- `riddle(n)` returns the smallest whole numbers $(x, y)$ with $y > 0$ and $x^2 - n y^2 = 1$. The first of the fractions that fulfills this gives them.

### Example

The numbers for A4 paper, and two riddles that look alike. In 1657 Pierre de Fermat asked others for the solution of the second one.

```python
print(terms(2, 6), fractions_of(terms(2, 6)))
print(terms(7, 9), fractions_of(terms(7, 9))[:4])
print(riddle(60), riddle(61))
```

```text output
[1, 2, 2, 2, 2, 2] [(1, 1), (3, 2), (7, 5), (17, 12), (41, 29), (99, 70)]
[2, 1, 1, 1, 4, 1, 1, 1, 4] [(2, 1), (3, 1), (5, 2), (8, 3)]
(31, 4) (1766319049, 226153980)
```

### Rules

- `count` is 1 or more. Use no floats: for $n = 10^{30} + 1$ they are too coarse.
- `terms` raises a `ValueError` if $n$ is a square or smaller than 2. `riddle` does the same.
- `fractions_of` works for every list of terms whose later entries are 1 or more, not only for those of roots. The first entry may be 0.
- For $\sqrt{n}$, the first $\frac{p}{q}$ among the fractions with $p^2 - n q^2 = 1$ is the smallest solution. You may rely on that.
- `riddle` has to be fast for every $n$ up to 1,000. Trying all $y$ is not.

### Hints

<details>
<summary>Hint 1: the whole part of a root</summary>

`math.isqrt(n)` gives $\lfloor \sqrt n \rfloor$ exactly, for numbers of any size. How can you tell with it whether $n$ is a square?

</details>

<details>
<summary>Hint 2: from the terms to a fraction</summary>

You could compute each fraction from its last term backward. There is a shorter way: $p_k = a_k p_{k-1} + p_{k-2}$, and the same for $q$. Begin with $(1, 0)$ and before that $(0, 1)$, and check with $1, 2, 2$ that you get $\frac{1}{1}, \frac{3}{2}, \frac{7}{5}$.

</details>

<details>
<summary>Hint 3: how many terms does the riddle need?</summary>

You cannot know it before. Take more and more terms until one of the fractions fits, or write the terms as a generator that never ends and let both functions take what they need.

</details>

## Theory

### Where the formula comes from

Let $x_k = \frac{\sqrt n + m_k}{d_k}$ be the number whose whole part is $a_k$. Take the whole part away and turn the rest upside down:

$$x_{k+1} = \frac{1}{x_k - a_k} = \frac{d_k}{\sqrt n - (d_k a_k - m_k)} = \frac{d_k}{\sqrt n - m_{k+1}} = \frac{d_k (\sqrt n + m_{k+1})}{n - m_{k+1}^2} = \frac{\sqrt n + m_{k+1}}{d_{k+1}}$$

$d_{k+1}$ is a whole number: $d_k$ divides $n - m_k^2$, and $m_{k+1}$ differs from $-m_k$ by a multiple of $d_k$. The root in the formula for $a_{k+1}$ may be replaced by its whole part $a_0$, since a whole number over a whole number passes the next whole number at the same moment.

### Why this shows that the root is no fraction

For a fraction $\frac{p}{q}$ the same procedure is Euclid's algorithm for $p$ and $q$, and it ends, because the remainders get smaller. For $\sqrt n$ the rest $x_k - a_k$ is never 0, unless $n$ is a square. The terms do not end, so it is no fraction. They repeat, though: $m_k$ and $d_k$ are bounded, so there are finitely many states. For $\sqrt 7$ the terms are $2, \overline{1, 1, 1, 4}$.

### How close they are

Two fractions in a row differ by $\frac{1}{q_k q_{k+1}}$, and the root lies between them. So

$$\left| \sqrt n - \frac{p_k}{q_k} \right| < \frac{1}{q_k q_{k+1}} \le \frac{1}{q_k^2}$$

A decimal number with the denominator $q$ is off by up to $\frac{1}{2q}$.

## Explanation

From $x^2 - n y^2 = 1$ follows $\frac{x}{y} = \sqrt{n + \frac{1}{y^2}}$. So $\frac{x}{y}$ is extremely close to the root, closer than any fraction can be that is not among those of the continued fraction. This is why it is enough to look there.

For 60 one finds 31 and 4 by hand. For 61 the smallest solution has ten digits, and a program that tries every $y$ has 226 million of them to go. Whoever believes after a million attempts that there is no solution is wrong. That there always is one was proved by Joseph-Louis Lagrange in 1768. The solution for 61 was known in India to Bhaskara II, five hundred years before Fermat asked.

With the same method one finds $\frac{22}{7}$ and $\frac{355}{113}$ for $\pi$, the numbers of teeth for gears with a given ratio, and the 12 tones of an octave: $\frac{7}{12}$ is such a fraction for $\log_2 \frac{3}{2}$. In [Shor's algorithm](quantum-shor) it turns a measurement into a period.

## Afterwards

<details>
<summary>How do you compute the terms of a continued fraction?</summary>

Write down the whole part, subtract it, turn the rest upside down, and repeat.

</details>

<details>
<summary>What do the terms of a fraction look like, and what those of a root that is no whole number?</summary>

Those of a fraction end, as Euclid's algorithm does. Those of a root never end, and they repeat.

</details>

<details>
<summary>How good are the fractions that one gets by stopping?</summary>

The error is smaller than 1/q², and no fraction with a smaller denominator is closer. A decimal number with denominator q is off by up to 1/(2q).

</details>
