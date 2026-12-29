---
name: logic-proof-by-remainders
title: Infinitely many numbers, and four cases are enough (proof by remainders)
tags: [logic, number theory, proofs]
difficulty: Intermediate
---

## Statement

Can you write 1,000,003 as the sum of two squares? You could try all pairs. For a number with a hundred digits you could not. There is a short proof that it does not work, and it consists of a few cases that a program can go through.

Divide by 4 and look at the remainder. If two numbers leave the same remainder, their squares do so too. So there are only four cases, and the squares leave 0, 1, 0 and 1. The sum of two squares can leave 0, 1 or 2, and never 3. But 1,000,003 leaves 3.

With other sums and other divisors this works as well. The left side of an equation

$$c_1 x_1^{k_1} + c_2 x_2^{k_2} + \dots = n$$

is given as a list of pairs `(c, k)`. The unknowns are whole numbers, also negative ones. So `[(1, 2), (1, 2)]` is $x^2 + y^2$ and `[(1, 3), (-2, 2)]` is $x^3 - 2y^2$. Write two functions.

- `reachable(terms, m)` returns the set of all remainders from 0 to $m - 1$ that the left side can leave when it is divided by $m$.
- `obstacle(terms, n, limit)` returns the smallest $m$ with $2 \le m \le$ `limit` for which the remainder of $n$ cannot be reached. This $m$ is a proof that the equation has no solution. If there is no such $m$, it returns `None`.

### Example

Two squares, three squares and three cubes. For 42, no divisor up to 100 gives a proof.

```python
print(reachable([(1, 2), (1, 2)], 4), reachable([(1, 3)] * 3, 9))
print(obstacle([(1, 2)] * 2, 1_000_003, 100))
print(obstacle([(1, 2)] * 3, 1_000_007, 100))
print([obstacle([(1, 3)] * 3, n, 100) for n in (3, 4, 5, 6, 42)])
x, y, z = -80538738812075974, 80435758145817515, 12602123297335631
print(x**3 + y**3 + z**3)
```

```text output
{0, 1, 2} {0, 1, 2, 3, 6, 7, 8}
4
8
[None, 9, 9, None, None]
42
```

### Rules

- `terms` has 1 to 4 pairs. Each $c$ is a whole number other than 0, and $k$ is 1 or more.
- $n$ may be negative or 0. Remainders are always from 0 to $m - 1$, as Python's `%` gives them.
- For `m = 1` the only remainder is 0.
- `limit` is at most 100. `obstacle` has to be done within a second, so it may not try all combinations of all unknowns.

### Hints

<details>
<summary>Hint 1: which values of x are needed?</summary>

$x$ and $x + m$ leave the same remainder, and so do all their powers. So how many values of $x$ do you have to look at?

</details>

<details>
<summary>Hint 2: one term after the other</summary>

With four unknowns and $m = 100$ there are 100 million combinations. But after two terms, all that counts is which remainders have been reached, and these are at most 100. Begin with the set `{0}`.

</details>

## Theory

### Why a few cases say something about all numbers

Let $a$ and $b$ leave the same remainder, so $b = a + m t$. Then $b^k = a^k + m \cdot (\dots)$, because in $(a + mt)^k$ every other part contains $mt$. So $a^k$ and $b^k$ leave the same remainder, and the same holds for sums and for multiples. The left side of the equation has, seen from $m$, only finitely many different inputs. Going through them *is* the proof. It is a proof by cases, with $m$ cases for each unknown.

A counterexample needs a single number. A proof for infinitely many numbers needs a reason why finitely many cases stand for all. Here the reason is the remainder.

### What "no obstacle" means

It means nothing, as long as you have no solution. $x^2 + y^2 + z^2 + w^2 = -1$ has an obstacle for no $m$ at all, and it has no solution, for a different reason: squares are not negative.

For three cubes, the remainder by 9 excludes all $n$ that leave 4 or 5. Whether every other $n$ is the sum of three cubes, nobody knows. For 42, the answer was found only in 2019, and you can check it in the example.

## Explanation

The set of reached remainders is all that has to be kept, so the cost grows with the *number* of terms and not with the number of combinations. Whoever goes through all combinations gets the same set and waits.

For $m = 4$, the squares leave only 0 and 1, and this is why 4 is a good divisor for squares. For cubes, 9 is one: they leave 0, 1 and 8. A divisor for which every remainder occurs proves nothing.

`obstacle` is a search for a proof, and what it finds can be checked by hand. Whoever does not trust the program looks at the remainders by 4 and needs a minute. Such a short piece of evidence is called a *certificate*.

The same idea finds slips in long multiplications: compare the remainders by 9 of both sides, which are the remainders of the sums of digits. If they differ, there is a mistake. If they agree, there may be one.

## Afterwards

<details>
<summary>Why is a number that leaves 3 when divided by 4 never the sum of two squares?</summary>

Squares leave 0 or 1 when divided by 4, so a sum of two leaves 0, 1 or 2.

</details>

<details>
<summary>How can finitely many cases prove something about all whole numbers?</summary>

If the claim depends only on the remainder of the number, each remainder stands for infinitely many numbers. Then all remainders together are all numbers.

</details>

<details>
<summary>An equation has solutions for the remainders of every divisor that you tried. Does it have a solution?</summary>

That does not follow. The remainders can only exclude. A solution has to be shown, or its existence proved in another way.

</details>
