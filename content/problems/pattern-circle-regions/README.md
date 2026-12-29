---
name: pattern-circle-regions
title: 1, 2, 4, 8, 16, and then 31 (regions of a circle)
tags: [math, counting, patterns]
difficulty: Beginner
---

## Statement

Mark some points on a circle and join every two of them with a straight line. Into how many regions is the disk cut? With 1, 2, 3, 4 and 5 points there are 1, 2, 4, 8 and 16. Whoever sees these numbers knows how it goes on. With 6 points there are 31.

A pattern is a question and no answer. The answer comes from a reason, and here it is a short one. Draw the lines one after the other. A new line that crosses $k$ of the earlier ones is cut into $k + 1$ pieces by them, and each piece cuts one region in two. So this line adds $k + 1$ regions.

The $n$ points are numbered 0 to $n - 1$ around the circle. A line is a tuple of two different points, in either order. Write three functions.

- `cross(a, b)` returns whether the lines `a` and `b` cross inside the circle. Lines that share a point of the circle do not.
- `regions(lines)` returns the number of regions after all lines of the list have been drawn.
- `first_break(guess, truth, limit)` returns the smallest `n` from 1 to `limit` for which `guess(n)` and `truth(n)` differ, or `None` if there is none.

### Example

All lines between `n` points, for `n` from 1 to 10. Look at the last number, too.

```python
from itertools import combinations

def all_lines(n):
    return list(combinations(range(n), 2))

print([regions(all_lines(n)) for n in range(1, 11)])
print(first_break(lambda n: 2 ** (n - 1), lambda n: regions(all_lines(n)), 10))
print(cross((0, 2), (1, 3)), cross((0, 1), (2, 3)), cross((0, 2), (2, 3)))
```

```text output
[1, 2, 4, 8, 16, 31, 57, 99, 163, 256]
6
True False False
```

### Rules

- Without a line there is one region.
- No line stands twice in the list, not in the other direction either. The list need not hold all lines that are possible.
- The points lie so that no three lines meet in one point inside the circle.
- `limit` itself is tried as well.

### Hints

<details>
<summary>Hint 1: walk around the circle</summary>

Start at one end of `a` and walk around the circle until you are back. When do the lines cross: in which order do you meet the other end of `a` and the two ends of `b`?

</details>

<details>
<summary>Hint 2: one end on each side</summary>

The line `a` divides all other points into those between its ends and the rest. `min(a)` and `max(a)` tell you which numbers lie between. How many ends of `b` have to be there?

</details>

<details>
<summary>Hint 3: what to keep</summary>

For each line, count how many of the lines before it it crosses. Which part of the list is that?

</details>

## Theory

### The formula behind it

Every line adds 1 and every crossing adds 1. The disk alone is 1 region. Two points give a line, so there are $\binom{n}{2}$ lines. Four points give exactly one crossing: of the three ways to join them in pairs, one crosses. So there are $\binom{n}{4}$ crossings, and

$$R(n) = 1 + \binom{n}{2} + \binom{n}{4}$$

### Why it looks like doubling

Each entry of Pascal's triangle is the sum of two in the row above it. With that, the formula becomes

$$R(n) = \binom{n-1}{0} + \binom{n-1}{1} + \binom{n-1}{2} + \binom{n-1}{3} + \binom{n-1}{4}$$

A whole row of the triangle adds up to $2^{n-1}$. Up to $n = 5$, these five numbers are the whole row. For $n = 6$ the row has a sixth number, a 1, and it is missing in the sum: $32 - 1 = 31$. For $n = 10$ the first half of the row is there, and that is $2^9 / 2 = 256$, once more a power of two.

## Explanation

The code does not know the formula. It counts what happens, and works for any set of lines. That is worth having: from a second way to the same number one learns whether the formula is right.

`cross` uses no coordinates. Whether two lines in a circle cross depends only on the order of their four ends, so there is nothing to round.

The guess $2^{n-1}$ passes five tests. In a program, five cases that work are as little a proof as here. `first_break` can only ever say no: if it returns `None`, the claim has survived up to `limit`, and nothing is known about the next number.

## Afterwards

<details>
<summary>Into how many regions do all lines between 6 points on a circle cut it, and why not 32?</summary>

Into 31. Each line and each crossing adds one region, which gives $1 + 15 + 15$. The doubling before that is a coincidence of small numbers.

</details>

<details>
<summary>A claim about all whole numbers was tried for the first million. What do you know?</summary>

That it has no counterexample among them. Whether it is true for all needs a reason that does not depend on the number.

</details>

<details>
<summary>How many crossings do all lines between n points on a circle have?</summary>

As many as there are ways to choose four of the points, since each four give exactly one crossing.

</details>
