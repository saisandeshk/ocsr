---
name: group-check-a-table
title: Is this table a group? If not, show why (the group axioms)
tags: [groups, algebra, symmetry]
difficulty: Beginner
---

## Statement

Adding hours on a clock, turning a square, and shuffling three cards look like different things. Written as tables they are of one kind: a *group*. Three laws make a table a group, and everything that is proved from the three laws holds for clocks, squares and cards at once. A program can check the laws, and if one is broken, it should say where.

The table of a group with $n$ elements $0, 1, \dots, n - 1$ is a list of $n$ lists, and `table[a][b]` is the product $a * b$. The laws are:

- *neutral element*: there is an $e$ with $e * a = a$ and $a * e = a$ for all $a$;
- *inverses*: for each $a$ there is a $b$ with $a * b = e$ and $b * a = e$;
- *associativity*: $(a * b) * c = a * (b * c)$ for all $a, b, c$.

Write three functions.

- `table_of(things, op)` gets a list of $n$ things and a function `op(x, y)`, and returns the table. The things are numbered by their place in the list.
- `flaw(table)` returns `None` if the table is a group. Otherwise it returns one broken law with a proof: `("neutral",)`, `("inverse", a)` for an $a$ without an inverse, or `("associative", a, b, c)` for three elements that break the law.
- `orders(table)` returns for each element $a$ of a group how many factors $a * a * \dots * a$ it takes to get $e$.

### Example

A clock with six hours. Then the same clock with subtraction. The last table has a neutral element and all inverses, and each number appears once in every row and column. It looks like a group and is none.

```python
clock = table_of(range(6), lambda x, y: (x + y) % 6)
print(clock[4], flaw(clock), orders(clock))
print(flaw(table_of(range(6), lambda x, y: (x - y) % 6)))
trap = [[0, 1, 2, 3, 4], [1, 0, 3, 4, 2], [2, 4, 0, 1, 3],
        [3, 2, 4, 0, 1], [4, 3, 1, 2, 0]]
law, a, b, c = flaw(trap)
print(law, trap[trap[a][b]][c] != trap[a][trap[b][c]])
```

```text output
[4, 5, 0, 1, 2, 3] None [1, 6, 3, 2, 3, 6]
('neutral',)
associative True
```

### Rules

- Every entry of a table is one of the numbers $0, \dots, n - 1$, and $n$ is between 1 and 60.
- If several laws are broken, any true report is accepted. An inverse can only be missing if there is a neutral element.
- In `table_of`, the things are different from each other, and `op` always returns something that is equal to one of them.
- `orders` is only called for groups. The neutral element has the order 1.

### Hints

<details>
<summary>Hint 1: one law after the other</summary>

Look for $e$ first. Without it, one cannot ask for inverses. How many products do you have to compare for associativity? For $n = 60$ that is no problem.

</details>

<details>
<summary>Hint 2: names in place of things</summary>

A dictionary from each thing to its number makes `table_of` one line. For things that cannot be keys of a dictionary, `list.index` works too.

</details>

## Theory

### What follows from three laws

There is only one neutral element: if $e$ and $f$ both are neutral, then $e = e * f = f$. And each element has only one inverse: if $b$ and $c$ both are inverse to $a$, then

$$b = b * e = b * (a * c) = (b * a) * c = e * c = c$$

Look at the middle step: this needs associativity. One more consequence: in $a * x = b$, one can multiply by the inverse of $a$ from the left and gets $x = a^{-1} * b$, exactly one solution. So every number appears exactly once in each row, and in each column too.

### Why the last example is a trap

The other direction is wrong. A table in which every number appears once in each row and column, with a neutral element, can still break the third law. In `trap`, $a * a = 0$ for every $a$. If it were a group with five elements, then $\{0, 1\}$ would be a smaller group inside, with two elements. By a theorem of Lagrange, 2 would have to divide 5.

One does not see associativity by looking at a table, as one sees a missing neutral element. The plain way is to compare the two sides for all $n^3$ triples.

### Orders

The powers $a, a^2, a^3, \dots$ cannot all be different, as there are only $n$ elements. If $a^i = a^j$ with $i < j$, one multiplies by the inverse of $a^i$ and gets $a^{j-i} = e$. So each element has an order.

## Explanation

`flaw` returns a *witness*. "Not associative" alone would have to be believed. With $a, b, c$ in hand, anybody can check it with four look-ups. Good programs that say "no" do the same.

Subtraction on the clock fails at the first law: $a - 0 = a$, but $0 - a$ is not $a$. The rule $a * e = a$ alone is not enough.

The numbers in `orders` for the clock with six hours are 1, 6, 3, 2, 3, 6. All of them divide 6. That is no accident, and [shuffled cards](group-shuffles) show why.

Évariste Galois used groups around 1830 to decide which equations have a solution formula. His groups were sets of permutations. Arthur Cayley described groups by their tables in 1854, and the tables are named after him.

## Afterwards

<details>
<summary>What are the three laws of a group?</summary>

There is a neutral element, each element has an inverse, and (a ∗ b) ∗ c = a ∗ (b ∗ c).

</details>

<details>
<summary>Why does each number appear only once in a row of a group's table?</summary>

If a ∗ x = a ∗ y, multiply by the inverse of a from the left. Then x = y.

</details>

<details>
<summary>Is ordinary multiplication on {1, …, 10} modulo 11 a group? And modulo 10 on {1, …, 9}?</summary>

The first yes, since 11 is prime and every number has an inverse. The second no: 2 · 5 = 10, which is 0, and 0 is not in the set.

</details>
