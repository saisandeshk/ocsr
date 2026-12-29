---
name: numbers-well-defined
title: 1/2 or 2/4, and the answer must not depend on it (well-defined)
tags: [math, fractions, equivalence]
difficulty: Intermediate
---

## Statement

Why not add fractions like this: tops together, bottoms together, $\frac{1}{2} + \frac{1}{3} = \frac{2}{5}$? One could say that it gives a wrong result. The real trouble comes earlier. Write $\frac{2}{4}$ for $\frac{1}{2}$, and the same rule says $\frac{3}{7}$. The rule has two answers to one question, so it is no rule for *numbers*. It is a rule for ways to write them.

A fraction is a pair of whole numbers, and many pairs are the same number. The same trick makes negative numbers from natural ones: the pair $(2, 5)$ stands for $2 - 5$, and so does $(4, 7)$. Each time one invents numbers in this way, one has to check for every operation that it does not depend on the pair that was chosen. Then it is *well-defined*.

Write four functions. `p` and `q` are pairs of whole numbers.

- `same_difference(p, q)` returns whether $(a, b)$ and $(c, d)$ stand for the same number $a - b = c - d$.
- `same_ratio(p, q)` returns whether they stand for the same number $\frac{a}{b} = \frac{c}{d}$. The second numbers are never 0.
- `classes(pairs, same)` sorts a list of pairs into groups that stand for the same number, as a list of lists.
- `two_answers(operation, same, pairs)` looks for a proof that an operation is not well-defined. Return a tuple `(p, q, r, s)` of pairs from the list with `same(p, r)` and `same(q, s)`, for which `operation(p, q)` and `operation(r, s)` are pairs that are *not* the same number. If there is none in the list, return `None`.

### Example

The usual sum of two fractions passes. The sum of tops and bottoms does not, and two ways to write one half are enough to see it.

```python
halves = [(1, 2), (2, 4), (1, 3), (2, 6), (-1, 2)]
print(classes(halves, same_ratio))
usual = lambda p, q: (p[0] * q[1] + q[0] * p[1], p[1] * q[1])
tops_and_bottoms = lambda p, q: (p[0] + q[0], p[1] + q[1])
print(two_answers(usual, same_ratio, halves))
p, q, r, s = two_answers(tops_and_bottoms, same_ratio, halves)
print(same_ratio(p, r), same_ratio(q, s))
print(same_ratio(tops_and_bottoms(p, q), tops_and_bottoms(r, s)))
```

```text output
[[(1, 2), (2, 4)], [(1, 3), (2, 6)], [(-1, 2)]]
None
True True
False
```

### Rules

- Compare without subtraction and without division: `same_difference` uses only `+` and `==`, and `same_ratio` only `*` and `==`. This way they work with nothing but the numbers that were there before.
- `classes` keeps the order: the groups in the order of their first pairs, and the pairs in each group in the order of the list. A pair that stands twice in the list stands twice in its group.
- `same` is always an equivalence: each pair is the same as itself, the order of the two does not matter, and if two are the same as a third, they are the same as each other.
- Any proof is right for `two_answers`. The four pairs need not be different. The operation always returns a pair that `same` can compare.
- The list `pairs` is not changed. It has at most 30 entries.

### Hints

<details>
<summary>Hint 1: a comparison without minus</summary>

$a - b = c - d$ uses subtraction, which natural numbers do not always have. Which equation says the same with sums only? Do the same with $\frac{a}{b} = \frac{c}{d}$ and products.

</details>

<details>
<summary>Hint 2: one pair stands for its group</summary>

To find the group of a pair, it is enough to compare it with one member of each group.

</details>

<details>
<summary>Hint 3: which four pairs?</summary>

Four loops over 30 pairs are 810,000 cases, and most of them are excluded early. Take only `r` from the group of `p` and `s` from the group of `q`. You can also keep `p` and `q` fixed as the first members of their groups. Why is that enough?

</details>

## Theory

### Numbers that are classes

Before negative numbers exist, $2 - 5$ has no meaning. But the pair $(2, 5)$ can be written down, and "$a + d = c + b$" is a question about natural numbers. Pairs that are the same in this sense form a class, and the class *is* the new number. $-3$ is the class of $(0, 3), (1, 4), (2, 5), \dots$

Fractions are made in the same way from pairs with the question $a \cdot d = c \cdot b$. The number "one half" is the class of all pairs like $(1, 2)$ and $(2, 4)$.

### What has to be checked

An operation for classes is given by a rule for pairs: take any member of each class, apply the rule, and return the class of the result. This makes sense only if "any" does no harm.

For the usual sum: let $(a, b)$ and $(a', b')$ be the same ratio, so $a b' = a' b$. The sums with $(c, d)$ are $(ad + cb, bd)$ and $(a'd + cb', b'd)$, and

$$(ad + cb)\, b' d = ab' d^2 + cb b' d = a' b d^2 + c b b' d = (a' d + c b')\, b d$$

So they are the same ratio. This is a proof for all pairs. The program checks a list of examples. It can refute a rule, and it cannot prove one.

## Explanation

If a rule fails for $(p, q)$ and $(r, s)$, it also fails for one of them and the first members of the two groups, since results that are both the same as a third one would be the same as each other. So it is enough to compare each pair of members with the result for the first ones.

"Tops and bottoms together" is not nonsense everywhere. If you hit 1 of 2 on Monday and 1 of 3 on Tuesday, you hit 2 of 5 in all. There, 1 of 2 and 2 of 4 are different things, since the number of tries counts. The rule is fine for *results of counting*, and has no meaning for ratios. Whoever averages percentages without their counts makes this mistake.

Programs have the same trouble. If `1/2` and `2/4` are stored as they come and compared as equal, every function has to give the same answer for both, and the hash as well. Python's `Fraction` avoids it by storing each class in one form, with lowest terms and a positive bottom. That is called a *canonical form*.

## Afterwards

<details>
<summary>What does it mean that an operation on fractions is well-defined?</summary>

The result does not depend on how the two numbers are written. Replace 1/2 by 2/4, and the answer is still the same number.

</details>

<details>
<summary>How are negative numbers built from natural ones?</summary>

As classes of pairs, where (a, b) stands for a − b. Two pairs are the same if a + d = c + b, which needs no subtraction.

</details>

<details>
<summary>Why is "tops together, bottoms together" right for hits and tries, and not for fractions?</summary>

For counts, 1 of 2 and 2 of 4 are different facts. As fractions they are the same number, and the rule gives two different results for it.

</details>
