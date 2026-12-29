---
name: numbers-from-empty-sets
title: Count with nothing but empty sets (building the natural numbers)
tags: [math, sets, recursion]
difficulty: Intermediate
---

## Statement

What is the number three? A definition may use only what is there already, and at the start of mathematics there is nothing. There is one thing that you can make from nothing: a set without members. From it you can build all numbers, and arithmetic along with them.

John von Neumann's idea is that each number is the set of all smaller numbers. Nothing is smaller than 0, so $0 = \{\}$. The next number after $n$ has all members of $n$ and in addition $n$ itself:

$$S(n) = n \cup \{n\}$$

So $1 = \{0\} = \{\{\}\}$, $2 = \{0, 1\} = \{\{\}, \{\{\}\}\}$, and so on. In Python, a set that can be a member of a set is a `frozenset`. `ZERO` is given. Write five functions. `m` and `n` are numbers of this kind.

- `successor(n)` returns the next number.
- `before(n)` returns the number before `n`. For `ZERO` it raises a `ValueError`.
- `less(m, n)` returns whether $m < n$.
- `plus(m, n)` and `times(m, n)` return the sum and the product. They follow from the successor alone:

$$m + 0 = m, \quad m + S(k) = S(m + k), \qquad m \cdot 0 = 0, \quad m \cdot S(k) = m \cdot k + m$$

### Example

`show(n)` is given, too. It writes a set down with its brackets. Look at how long three times two becomes.

```python
one = successor(ZERO)
two = successor(one)
three = successor(two)
print(show(ZERO), show(one), show(two), show(three))
print(less(two, three), less(three, two), less(two, two))
print(plus(two, two) == successor(three), before(three) == two)
six = times(three, two)
print(show(six).count("{"), "pairs of brackets")
```

```text output
{} {{}} {{}, {{}}} {{}, {{}}, {{}, {{}}}}
True False False
True True
64 pairs of brackets
```

### Rules

- Use no whole numbers in your program: no digits, and neither `len`, `range`, `sum`, `int` nor `enumerate`. A test looks for them.
- Every result is a `frozenset`, except that of `less`, which is `True` or `False`.
- The arguments are always numbers built from `ZERO` with `successor`, and results are at most 15.

### Hints

<details>
<summary>Hint 1: a comparison without a loop</summary>

Each number is the set of all smaller numbers. Read this sentence once more with `less(m, n)` in mind.

</details>

<details>
<summary>Hint 2: what is in three, and what is in the members of three?</summary>

The members of 3 are 0, 1 and 2. Which numbers are members of at least one of these? `frozenset().union(*sets)` is the union of all given sets.

</details>

<details>
<summary>Hint 3: each number is 0 or a successor</summary>

If `n` is not `ZERO`, it is the successor of `before(n)`. So the two equations for the sum cover all cases, and so do those for the product. They can be written down as they stand.

</details>

## Theory

### Why this is a copy of the numbers

Counting needs three things: a first number, a next one for each, and that the next one is always new. Here the last point has a reason. If $S(m) = S(n)$ and $m \ne n$, then $m \in n$ and $n \in m$. Then $m$ would be smaller than $n$ and $n$ smaller than $m$. For sets that are built up step by step from the empty one, this cannot be: whatever is a member was there earlier.

### What the union does

$n = S(k) = k \cup \{k\}$. The members of $n$ are $k$ and all smaller numbers. All members of these are smaller than $k$, and each number that is smaller than $k$ is a member of $k$. So the union of the members of $n$ is $k$.

### How long it gets

Let $b_n$ be the number of pairs of brackets in $n$. The outer pair counts 1, and inside stand all smaller numbers: $b_n = 1 + b_0 + \dots + b_{n-1}$. So $b_0 = 1$, and each number has twice as many as the one before: $b_n = 2^n$. The number 100, written out, has $10^{30}$ pairs of brackets. In memory it is small all the same, since each smaller number is stored once and only referred to.

## Explanation

Nobody computes in this way. The gain is another one: whatever can be said about sets can now be said about numbers, and there is only one kind of thing that one has to trust. In this sense all of mathematics can be built on sets.

`plus` and `times` are the two equations, line by line. A definition of this form is a recursion over $n$, and it works because each number is reached from 0 after finitely many steps. That 2 + 3 and 3 + 2 are the same is nowhere in the program. It is a theorem, and it is proved by induction.

Other choices would have done as well: one can take $S(n) = \{n\}$, which is what a chain of brackets is. Then a number has at most one member, and to compare two of them one has to walk down. In von Neumann's version the order is already there, as membership, and it goes on beyond all finite numbers: the set of all natural numbers is the first infinite one.

## Afterwards

<details>
<summary>What is the number 3 if numbers are built from sets?</summary>

The set of all smaller numbers, {0, 1, 2}, where each of these is again such a set. 0 is the empty set.

</details>

<details>
<summary>How are addition and multiplication defined from the successor alone?</summary>

By what happens for 0 and for a successor: m + 0 = m and m + S(k) = S(m + k), then m · 0 = 0 and m · S(k) = m · k + m.

</details>

<details>
<summary>Why are two cases enough to define a function on all natural numbers?</summary>

Every natural number is 0 or the successor of another one, and 0 is reached after finitely many steps back.

</details>
