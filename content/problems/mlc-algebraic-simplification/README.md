---
name: mlc-algebraic-simplification
title: A compiler tidies up a formula
tags: [compilers, trees, recursion]
difficulty: Intermediate
---

## Statement

Programs that are written by programs are full of work that does nothing: times 1, plus 0, a number minus itself. The place of an element in memory, for example, is `row * width + column`, and for the first row this is `0 * width + column`. A compiler for tensor programs removes such things before it writes code, because each operation would run once in every thread.

An expression is one of three things:

- a whole number, such as `3`,
- the name of a variable, such as `"x"`,
- an operation `(op, left, right)`, where `op` is `"+"`, `"-"` or `"*"`, and both sides are expressions.

Write `simplify(expr)`. It simplifies both sides of an operation first, and then looks whether one of these rules fits, where $a$ stands for any expression:

| | becomes |
| --- | --- |
| number op number | the result |
| $a + 0$, $\ 0 + a$, $\ a - 0$, $\ a \cdot 1$, $\ 1 \cdot a$ | $a$ |
| $a \cdot 0$, $\ 0 \cdot a$, $\ a - a$ | $0$ |

### Example

One rule makes room for the next. In the second expression, `y * 0` becomes 0, then `x + 0` becomes `x`, and then both sides are the same.

```python
print(simplify(("+", ("*", 0, "width"), "column")))
print(simplify(("-", ("+", "x", ("*", "y", 0)), "x")))
print(simplify(("*", ("+", "x", 2), ("-", 5, 3))))
```

```text output
column
0
('*', ('+', 'x', 2), 2)
```

### Rules

- Two expressions are the same if they are written the same. `x + y` and `y + x` are different here.
- Nothing else is changed. `0 - x` stays, and so does `(x + 2) + 3`.
- An expression is at most a few hundred operations deep, so the function may call itself.

### Hints

<details>
<summary>Hint 1: what has nothing to simplify?</summary>

A number and a name stay as they are. How do you tell them from an operation?

</details>

<details>
<summary>Hint 2: first the inside</summary>

Call the function for the left side and for the right side, and go on with what comes back. Looking at the rules before that misses everything that becomes 0 or 1 only later.

</details>

<details>
<summary>Hint 3: when are both sides numbers?</summary>

`isinstance(a, int)` tells a number from a name and from an operation. A comparison such as `a == 0` works for all three, and is false for the other two.

</details>

## Theory

### Why once is enough

Each rule returns a number or one of the two sides. The sides have been simplified before, so there is nothing left to do in them. So one walk from the inside to the outside finds everything that these rules can find, and a second walk changes nothing.

From the outside to the inside this would not hold. In `(x * 0) + y`, the plus has nothing to simplify at first. Only when its left side has become 0, the rule for $0 + a$ fits.

With richer rules this is lost. If a rule builds a new operation, for instance $(a + 2) + 3 \to a + 5$, the new one may fit another rule. Compilers then repeat until nothing changes, or collect all forms at once and choose the cheapest at the end.

## Explanation

The rule for two numbers has to come first. Otherwise `2 - 2` is still right by luck, but `3 * 4` stays as it is.

These rules hold for whole numbers. For floating point, some of them are wrong, and compilers leave them out unless you allow it. $a \cdot 0$ is `nan` if $a$ is infinite or `nan`, and so is $a - a$. Even $a + 0$ changes something: $-0.0 + 0.0$ gives $+0.0$. Options such as `-ffast-math` say that these cases do not matter to you.

This is one of the first steps in compilers such as XLA, TVM or the one in `torch.compile`, and in all of them it is a list of small rules like this one, only longer. Their next step is often to find [the same work that is done twice](mlc-uop-graph-toposort).

## Afterwards

<details>
<summary>Why does a compiler simplify the inside of an expression before the outside?</summary>

What is inside may become 0, 1 or equal to its neighbor, and only then a rule fits outside.

</details>

<details>
<summary>Why may a compiler not replace a * 0 by 0 for floating point numbers?</summary>

If $a$ is infinite or `nan`, the product is `nan`, not 0. The result would change.

</details>
