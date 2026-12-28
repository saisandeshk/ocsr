---
name: problem-8-solve-a-2-2-linear-system
title: Where two lines meet
tags: [math, linear-algebra, linear-systems]
difficulty: Beginner
---

## Statement

One phone plan costs 10 a month and 2 for each gigabyte, another one 4 a month and 5 for each. From how many gigabytes on is the first one cheaper? Two prices, two lines, and the question is where they meet.

A line in the plane is an equation $a x + b y = c$. Two of them are a system of two equations:

$$\begin{aligned} a_1 x + b_1 y &= c_1 \\ a_2 x + b_2 y &= c_2 \end{aligned}$$

Usually the lines cross in one point. They can also be parallel and never meet, or be the same line, written in two ways.

A line is given as a tuple `(a, b, c)` of whole numbers. Write two functions.

`count_solutions(first, second)` returns how many points lie on both lines: `1`, `0` or `math.inf`.

`meet(first, second)` returns the point as a pair `(x, y)` of `Fraction`s. If there is not exactly one, it raises a `ValueError`.

### Example

The two phone plans: $y = 10 + 2x$ is $-2x + y = 10$, and the other one is $-5x + y = 4$. At 2 gigabytes both cost 14.

```python
x, y = meet((-2, 1, 10), (-5, 1, 4))
print(x, y)
print(count_solutions((1, 2, 3), (2, 4, 6)))
print(count_solutions((1, 2, 3), (2, 4, 7)))
```

```text output
2 14
inf
0
```

### Rules

- In each line, `a` and `b` are not both 0. One of them may be.
- The result is exact, so use no floats on the way.

### Hints

<details>
<summary>Hint 1: get rid of one unknown</summary>

Multiply the first equation by $b_2$ and the second by $b_1$, and subtract. The $y$ is gone. By what do you have to divide to get $x$?

</details>

<details>
<summary>Hint 2: when this number is 0</summary>

The same number stands below the line for $y$. It is 0 exactly when the lines have the same direction. What tells you then whether they are the same line?

</details>

## Theory

### One number decides

Getting rid of $y$, and in the same way of $x$, gives

$$(a_1 b_2 - a_2 b_1)\, x = c_1 b_2 - c_2 b_1, \qquad (a_1 b_2 - a_2 b_1)\, y = a_1 c_2 - a_2 c_1$$

The number in the brackets is the *determinant* of the system. If it is not 0, one can divide, and there is exactly one solution.

If it is 0, then $a_1 : b_1$ and $a_2 : b_2$ are the same proportion, and the lines are parallel. The equations then say $0 = c_1 b_2 - c_2 b_1$ and $0 = a_1 c_2 - a_2 c_1$. If both are true, one line is a multiple of the other, and every point of it is a solution. If one is false, no $x$ and no $y$ can repair that.

## Explanation

With `Fraction`, the comparison with 0 is exact, and so is the result. With floats, `0.1 * 0.6 - 0.3 * 0.2` may come out as a tiny number that is not 0, and two parallel lines meet somewhere far away. Programs with floats therefore ask whether the determinant is small compared with the products that it is made of.

It is tempting to solve both equations for $y$ and set them equal. For a line like $x = 3$ this divides by 0. The form $ax + by = c$ has room for every line.

For two unknowns, the formula is the shortest way. For $n$ unknowns, formulas with determinants need far too much work, and one takes [elimination](math-gaussian-elimination).

## Afterwards

<details>
<summary>How many solutions can two linear equations with two unknowns have?</summary>

One, none, or infinitely many: the lines cross, are parallel, or are the same.

</details>

<details>
<summary>What does a determinant of 0 say about the two lines?</summary>

They have the same direction. They are parallel, or they are one line.

</details>
