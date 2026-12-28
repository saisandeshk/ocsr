---
name: compiler-symbolic-diff
title: A derivative that grows and grows, and hardly does (symbolic differentiation)
tags: [compilers, autograd]
difficulty: Intermediate
---

## Statement

At school one differentiates formulas with a handful of rules, and a program can do the same. Give it a formula, and it returns the formula of the derivative. For a network this seems to be hopeless: the derivative of a formula with 500 operations has nearly 4,000 of them. But if one looks closer, it is the same few dozen again and again.

An expression is a whole number, the name of a variable, or a tuple `("+", a, b)` or `("*", a, b)` of two expressions. So $3x + y$ is `("+", ("*", 3, "x"), "y")`. Write two functions.

`derivative(e, by)` returns the derivative of `e` by the variable `by`, as an expression again:

| `e` | derivative |
| --- | --- |
| `by` itself | `1` |
| a number, or another variable | `0` |
| `("+", a, b)` | `("+", da, db)` |
| `("*", a, b)` | `("+", ("*", da, b), ("*", a, db))` |

A sum with 0 is only the other part, a product with 0 is 0, and a product with 1 is only the other factor. So 0 and 1 never stand as parts of a result, unless they were in `e` already.

`size(e)` returns the pair of two numbers: how many operations one writes down when the expression is written out, and how many *different* ones there are among them. Two are the same if they are equal as expressions.

### Example

The derivative of $3x^2 + 2x$. Then $f \leftarrow f \cdot f + x$, again and again.

```python
square = ("*", "x", "x")
print(derivative(("+", ("*", 3, square), ("*", 2, "x")), "x"))
f = "x"
for k in range(1, 9):
    f = ("+", ("*", f, f), "x")
    if k % 4 == 0:
        print(k, "f", size(f), "derivative", size(derivative(f, "x")))
```

```text output
('+', ('*', 3, ('+', 'x', 'x')), 2)
4 f (30, 8) derivative (112, 20)
8 f (510, 16) derivative (3840, 44)
```

### Rules

- Nothing else is made simpler: `("+", "x", "x")` stays as it is, and so does `("*", 2, 3)`.
- Numbers and variables are no operations.
- Expressions have some thousands of operations at most.

### Hints

<details>
<summary>Hint 1: a function that joins</summary>

Write one small function for a sum and one for a product, which look at their parts for 0 and 1 before they make a tuple. The rules for the derivative then need no special cases.

</details>

<details>
<summary>Hint 2: count and remember</summary>

Tuples can be the keys of a dictionary, and equal tuples are the same key. If the number of operations of an expression is known already, it need not be counted again. How many entries does the dictionary have at the end?

</details>

## Theory

### Why it grows

For a product, the derivative contains `a`, `b` and the derivatives of both. If `a` is long, it now stands there twice: once in the derivative, once as a factor. Each level of the formula repeats this, and after a few levels the written formula is many times as long. This is called *expression swell*.

### Why it does not really

Written out, a part that is used five times is there five times. In a program, it is computed once and gets a name. Then only the different operations count, and of those there are about three for each operation of the formula: the one itself, and the two products of its rule. The derivative of a formula therefore costs only a small multiple of the formula. If one works from the back, this even holds for the derivatives by *all* inputs together, and that is why networks with billions of weights can be trained at all.

## Explanation

The two helpers do more for the length than anything else. Without them the derivative of $3x$ is $0 \cdot x + 3 \cdot 1$, and nearly every part of a large result would be multiplied by 0 or 1.

`size` uses the dictionary twice: it remembers what was counted, and its length is the number of different operations. A compiler that finds equal parts and computes them once does *common subexpression elimination*, and the way to it is the same: [give equal things one key](mlc-uop-graph-toposort).

SymPy differentiates in this way, and prints the long formula. PyTorch and JAX never write a formula. They have a [list of steps](mlc-reverse-autodiff-graph-ir) in which each value has a name from the start, so nothing is there twice.

## Afterwards

<details>
<summary>What is expression swell?</summary>

The formula of a derivative gets many times as long as the formula itself, because the product rule repeats each factor. It is the same few parts again and again.

</details>

<details>
<summary>Why does it not matter for the training of networks?</summary>

In a program, equal parts are computed once. The different operations of the derivative are only a small multiple of those of the function.

</details>
