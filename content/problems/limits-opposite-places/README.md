---
name: limits-opposite-places
title: Two opposite places on the equator with the same temperature (intermediate values)
tags: [continuity, bisection, exact arithmetic]
difficulty: Intermediate
---

## Statement

At this moment there are two places on the equator, exactly opposite to each other, with the same temperature. Nobody has measured them, and still it is certain. The proof is the intermediate value theorem, and it does more than to assure you: it finds the two places while looking at only a few of a billion thermometers.

Along the equator stand `n` thermometers at equal distances, with the numbers $0, 1, \dots, n - 1$. Between two neighbors the temperature changes linearly, and after number $n - 1$ comes number 0 again. A place is a number $x$ with $0 \le x < n$, and the place opposite to it is $x + \frac n2$.

Write the function `opposite(read, n)`. A call `read(i)` returns the temperature of thermometer `i`. Return a place $x$ as an exact fraction, with $0 \le x < \frac n2$, such that the temperatures at $x$ and at $x + \frac n2$ are equal.

### Example

Six thermometers. The place $\frac{9}{5}$ lies between number 1 and number 2, and the opposite one between 4 and 5: both have 17.6 degrees. Then a billion thermometers, of which few are read.

```python
from fractions import Fraction
degrees = [12, 16, 18, 20, 24, 16]
x = opposite(lambda i: degrees[i], 6)
print(x, 16 + (x - 1) * (18 - 16), 24 + (x - 1) * (16 - 24))
reads = []
def read(i):
    reads.append(i)
    return i * (10**9 - i) % 1009 + i // 10**6
print(opposite(read, 10**9), len(reads))
```

```text output
9/5 88/5 88/5
27971801693/56 60
```

### Rules

- `n` is even and at least 2. `read` is called with whole numbers from 0 to $n - 1$ and returns an `int` or a `Fraction`.
- The result is exact, as an `int` or a `Fraction`. If there are several such places, any of them is accepted.
- `read` may be called at most $2 \log_2 n + 6$ times.

### Hints

<details>
<summary>Hint 1: one function in place of two places</summary>

Let $d(x)$ be the temperature at $x$ minus the temperature at the opposite place. You look for a zero of $d$. What is $d\!\left(\frac n2\right)$, compared with $d(0)$?

</details>

<details>
<summary>Hint 2: halve the interval, keep the promise</summary>

At one end $d$ is positive, at the other end negative. Look at the middle. In which half is there certainly a change of sign? In the end the two ends are neighbors.

</details>

<details>
<summary>Hint 3: the last step</summary>

Between two neighbors, $d$ is a straight line, since both temperatures are. Where does the line from the height $u > 0$ to the height $-v < 0$ cross 0?

</details>

## Theory

### Why there are two such places

Let $T(x)$ be the temperature and $d(x) = T(x) - T\!\left(x + \frac n2\right)$. After half a round, the two places have changed their roles:

$$d\left(\tfrac n2\right) = T\left(\tfrac n2\right) - T(n) = T\left(\tfrac n2\right) - T(0) = -d(0)$$

So either $d(0) = 0$, and one is done, or $d$ has different signs at 0 and at $\frac n2$. A continuous function that is positive at one end and negative at the other is 0 somewhere between. This is the intermediate value theorem. One needs nothing about the weather but that temperature does not jump.

### Bisection is the proof of the theorem

Keep an interval $[l, r]$ with $d(l)$ and $d(r)$ of different sign. In the middle, $d$ is 0, or it has the sign of one of the ends. Then the other half has ends with different signs again. The promise is kept, and the interval has half the length.

For any continuous function, the left ends rise and the right ends fall toward a common point $c$, which exists because the real numbers have no gaps. By continuity $d(c)$ is the limit of values that are at least 0, and also of values that are at most 0. So $d(c) = 0$. For fractions alone the theorem is wrong: $x^2 - 2$ changes its sign between 1 and 2, and is 0 at no fraction.

Here the function is linear between neighbors, and one can stop at length 1. The zero of the line from $(l, u)$ to $(l + 1, -v)$ is $l + \frac{u}{u + v}$, a fraction.

## Explanation

Each round reads two thermometers. For a billion places about 30 rounds are needed, and so some 60 readings. The search never sees the rest and does not need to: whatever the others show, there is a zero between the two ends.

The theorem says nothing about how many such places there are, and the search does not find all of them. Their number, counted over half the equator, is odd, if $d$ crosses 0 each time and does not only touch it.

The same argument shows that a table with four legs of the same length can be put firmly on uneven ground by turning it, as long as the ground has no steps. For two quantities at once there is a theorem by Borsuk and Ulam: on the whole earth, there are always two opposite places with the same temperature *and* the same pressure.

## Afterwards

<details>
<summary>What does the intermediate value theorem say?</summary>

A continuous function that is negative at one end of an interval and positive at the other is 0 somewhere in between.

</details>

<details>
<summary>What is kept true in each round of a bisection?</summary>

The function has different signs at the two ends of the interval. So there is always a zero inside.

</details>

<details>
<summary>Why are there two opposite places on the equator with the same temperature?</summary>

The difference between the two changes its sign on the way around half of the equator, because the places exchange their roles. In between it is 0.

</details>
