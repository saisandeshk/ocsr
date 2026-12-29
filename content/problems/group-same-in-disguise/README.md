---
name: group-same-in-disguise
title: Two tables, one group in disguise (isomorphism)
tags: [groups, algebra, search]
difficulty: Advanced
---

## Statement

The numbers 1, 2, 3, 4 multiplied modulo 5, and the hours of a clock with four hours: write down both tables, and they look different. But if you rename 1, 2, 4, 3 to 0, 1, 2, 3, one table becomes the other. The two are the same group in disguise. For the turns of a rectangle no renaming works, although it also has four elements. How does one find the names, or prove that there are none?

A group is given by its table: `s[a][b]` is the product of the elements $a$ and $b$, all numbered from 0. Write two functions.

- `generators(s)` returns a short list of elements from which all others can be made by multiplying. Begin with an empty list. Go through the elements in order, and add each one that cannot be made from those that the list already has.
- `renaming(s, t)` returns a list $f$ that turns the first group into the second, so that $f(a * b) = f(a) * f(b)$ for all $a, b$, where the left product is looked up in `s` and the right one in `t`. If there is none, it returns `None`.

### Example

The multiplication modulo 5, with the number $x$ at the place $x - 1$. Then the clock, and the symmetries of a rectangle.

```python
times = [[(x * y) % 5 - 1 for y in range(1, 5)] for x in range(1, 5)]
clock = [[(x + y) % 4 for y in range(4)] for x in range(4)]
rectangle = [[x ^ y for y in range(4)] for x in range(4)]
print(times)
print(clock)
print(generators(times), generators(rectangle))
print(renaming(times, clock), renaming(times, rectangle))
```

```text output
[[0, 1, 2, 3], [1, 3, 0, 2], [2, 0, 3, 1], [3, 2, 1, 0]]
[[0, 1, 2, 3], [1, 2, 3, 0], [2, 3, 0, 1], [3, 0, 1, 2]]
[1] [1, 2]
[0, 1, 3, 2] None
```

### Rules

- Both tables are groups, with 1 to 24 elements. They may have different sizes, and then there is no renaming.
- The neutral element can always be made, from no factors at all. So it is never in the list of `generators`, and for a group with one element the list is empty.
- $f$ uses every element of the second group exactly once. If there are several renamings, any of them is accepted.
- Each call takes less than a second. The list of all $24!$ renamings is no way.

### Hints

<details>
<summary>Hint 1: how little is needed</summary>

If you know $f(a)$ and $f(b)$, what is $f(a * b)$? So for how many elements do you have to try all possible names?

</details>

<details>
<summary>Hint 2: from the generators to all</summary>

Start with the two neutral elements. Take each element that has a name already, multiply it by each generator, in both groups at the same time. Either you get a new name, or you can compare it with the name that is already there.

</details>

<details>
<summary>Hint 3: fewer candidates</summary>

If $a$ has to be multiplied by itself six times until the neutral element appears, the same is true for $f(a)$. So only elements of the same order are possible names.

</details>

## Theory

### A renaming that respects products

A map with $f(a * b) = f(a) * f(b)$ is called a *homomorphism*, and one that also hits every element exactly once is an *isomorphism*. Whatever can be said with products alone is then true in both groups or in neither. The neutral element goes to the neutral element: $f(e) = f(e * e) = f(e) * f(e)$, and only $e$ is equal to its own square. An element goes to one of the same order.

### Few choices decide everything

Let $g_1, \dots, g_k$ be generators. Every element is a product of these, so the $k$ values $f(g_i)$ determine all others. And $k$ is small. Each new generator makes the group that can be reached at least twice as large: the old one is a proper subgroup, and by Lagrange its size divides that of the new one. So $2^k \le n$, and for $n = 24$ one has $k \le 4$.

Therefore at most $n^k$ choices have to be tried, about $n^{\log_2 n}$, in place of $n!$. For each choice, one extends the names step by step. If this ends without a contradiction, and all names are different, then $f(x * g_i) = f(x) * f(g_i)$ holds for all $x$ and all generators. For a product with $b = g_1 g_2 \cdots$ one applies it factor by factor and gets $f(x * b) = f(x) * f(b)$.

## Explanation

The orders of the elements are a quick test, and often they are enough to say no: the clock has elements of the order 4, the rectangle has none. But they are not a complete test. There are groups with 16 elements whose orders agree completely, and which are still different. Only the search decides.

How many different groups are there? With 4 elements two, with 8 there are five, with 16 already fourteen, and with 1024 elements about 49 billion. If $n$ is a prime number, there is only one, the clock with $n$ hours.

The time of the search here grows like $n^{\log_2 n}$, faster than every fixed power of $n$. Whether there is a method for all groups whose time grows only like a power of $n$ is an open question.

## Afterwards

<details>
<summary>What is an isomorphism of groups?</summary>

A map that uses each element of the second group exactly once and respects products: f(a ∗ b) = f(a) ∗ f(b).

</details>

<details>
<summary>Why are the clock with four hours and the symmetries of a rectangle not the same group?</summary>

In the clock, 1 has the order 4. In the rectangle, every symmetry done twice gives the starting position.

</details>

<details>
<summary>How many values of an isomorphism can one choose freely?</summary>

At most those on the generators. All other values follow, since every element is a product of generators.

</details>
