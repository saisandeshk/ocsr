---
name: math-big-o-notation
title: From which size on?
tags: [math, big-o, growth]
difficulty: Beginner
---

## Statement

"This one needs $n \log n$ steps and that one $n^2$, so the first is faster." For ten entries it is often the other way around. The notation $f = O(g)$ says less than people think, and it says it exactly: there are two numbers, a factor $C$ and a size $n_0$, so that

$$f(n) \le C \cdot g(n) \quad \text{for all } n \ge n_0$$

Neither of them stands in the $O$. In practice, they decide. Find them for two functions that are given as programs, for all sizes from 1 up to a `limit`.

`holds_from(f, g, C, limit)` returns the smallest $n_0$, so that the inequality holds for every $n$ from $n_0$ to `limit`. If it fails at `limit` itself, it returns `None`.

`smallest_factor(f, g, n0, limit)` returns the smallest $C$ that is enough for all $n$ from $n_0$ to `limit`, as a `float`.

### Example

One method needs $100\, n \log_2 n$ steps and another one $n^2$. The first one wins from 997 on. At $n = 1$ it wins too, and at 2 no longer, so the first size at which it wins says nothing.

```python
import math

fast = lambda n: 100 * n * math.log2(n)
slow = lambda n: n * n
print([n for n in (1, 2, 10, 500, 1000) if fast(n) <= slow(n)])
print(holds_from(fast, slow, 1, 10_000))
print(holds_from(fast, slow, 10, 10_000))
print(round(smallest_factor(fast, slow, 1000, 10_000), 3))
```

```text output
[1, 1000]
997
59
0.997
```

### Rules

- `f` and `g` take a whole number from 1 on. `f(n)` is at least 0 and `g(n)` above 0.
- The inequality holds also when both sides are equal.
- `limit` is at least 1, and `n0` lies between 1 and `limit`.

### Hints

<details>
<summary>Hint 1: from the other end</summary>

If you walk up from 1, you never know whether the inequality breaks once more later. What do you know when you walk down from `limit` and come to the first $n$ at which it fails?

</details>

<details>
<summary>Hint 2: the factor</summary>

For a single $n$, which $C$ is needed at least? And for many of them together?

</details>

## Theory

### What the definition leaves out on purpose

A faster computer divides all numbers of steps by the same factor. Another programming language does too. If one wants to say something about the method and not about the machine, such a factor must not count, and that is what $C$ is for. $n_0$ allows for a slow start: tables that have to be built, or a term that is large at first and then no longer matters.

A larger $C$ gives a smaller $n_0$, and the other way around. There is not one right pair. One pair is enough.

### What a program cannot show

Every check up to a limit is a check up to a limit. $f(n) = n^2$ lies below $1000\, n$ for all $n$ up to 1,000, and it is still not $O(n)$. For any $C$, the inequality fails from some size on. To show it for all $n$, one needs an argument, for example: for $n \ge 1$, $3n^2 + 5n \le 3n^2 + 5n^2 = 8n^2$.

## Explanation

Walking down from `limit` stops at the last size that breaks the rule, and the one after it is the answer. A search upwards for the first $n$ with $f(n) \le C\, g(n)$ is the usual mistake. In the example it says 1.

The factor is the largest of the quotients $\frac{f(n)}{g(n)}$. If you look at it for growing `limit` and it settles down, $f = O(g)$ is likely. If it keeps growing, it is not.

Real libraries know about $n_0$. Python's `sort` puts runs of fewer than about 64 entries in order by insertion, which needs $n^2$ steps and is faster there. Matrix products have a method with about $n^{2.81}$ steps, and most libraries stay with $n^3$, because the other one wins only for very large matrices.

## Afterwards

<details>
<summary>What does $f = O(g)$ promise?</summary>

That there are a factor $C$ and a size $n_0$ so that $f(n) \le C\, g(n)$ for all $n \ge n_0$.

</details>

<details>
<summary>A method with $O(n \log n)$ is slower than one with $O(n^2)$ on your data. How can that be?</summary>

The data are smaller than $n_0$. The factor in front of $n \log n$ is large enough to matter there.

</details>

<details>
<summary>You have checked $f(n) \le C\, g(n)$ for all sizes up to a million. Is $f = O(g)$?</summary>

It is not shown. The inequality could break later. For all $n$, one needs an argument.

</details>
