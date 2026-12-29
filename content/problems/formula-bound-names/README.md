---
name: formula-bound-names
title: Which letters of a formula need a value? (free and bound names)
tags: [math, notation, recursion]
difficulty: Intermediate
---

## Statement

$$\sum_{i=1}^{n} i \cdot k$$

This formula has three letters, and it asks you for two of them. You have to say what $n$ and $k$ are. You cannot say what $i$ is: the formula uses it by itself, as a counter, and outside of the sum it does not exist. Whoever sees that can read a formula with five letters and three sums. In a program, this is the difference between an argument and the variable of a loop.

A formula is one of these:

| written | means |
| --- | --- |
| `7` | a whole number |
| `"n"` | the value of a name |
| `("+", a, b)` | $a + b$ |
| `("*", a, b)` | $a \cdot b$ |
| `("sum", i, low, high, body)` | $\sum_{i = \text{low}}^{\text{high}} \text{body}$ |

`a`, `b`, `low`, `high` and `body` are formulas again, and `i` is a name. Write two functions.

- `value(formula, known)` returns the number that the formula stands for. `known` is a dictionary from names to whole numbers.
- `free(formula)` returns the set of all names whose value has to come from outside.

### Example

First the formula from above. Then the sum of all products $i \cdot j$ with $i \le j \le n$, and the sum of the first 24 squares, which is a square itself.

```python
line = ("sum", "i", 1, "n", ("*", "i", "k"))
print(sorted(free(line)), value(line, {"n": 4, "k": 10}))
pairs = ("sum", "i", 1, "n", ("sum", "j", "i", "n", ("*", "i", "j")))
print(sorted(free(pairs)), value(pairs, {"n": 3}))
squares = ("sum", "i", 1, 24, ("*", "i", "i"))
print(sorted(free(squares)), value(squares, {}), 70 * 70)
```

```text output
['k', 'n'] 100
['n'] 25
[] 4900 4900
```

### Rules

- A sum counts in steps of 1, and `low` and `high` are both included. If `high` is smaller than `low`, the sum is empty, and its value is 0.
- `low` and `high` lie outside of the sum: the name of the counter does not mean the counter there, but whatever it means around the sum.
- A counter may have the name of something that is known already. In `body`, the name then means the counter. Afterwards it means what it did before.
- If a name is free and stands not in `known`, `value` raises a `KeyError`. A name in `known` that the formula does not use does no harm.
- `known` is not changed.

### Hints

<details>
<summary>Hint 1: what does each kind of formula do?</summary>

Write one branch for each row of the table. Four of them are short, and the parts are formulas again, so the function can call itself.

</details>

<details>
<summary>Hint 2: a sum changes what is known</summary>

For each number that the counter takes, the body is computed with one more thing known. Make a new dictionary for that. What would go wrong if you put the counter into the old one?

</details>

<details>
<summary>Hint 3: free in which part?</summary>

`low` and `high` do not see the counter, and `body` does. So from which of the three sets do you take the counter away?

</details>

## Theory

### Renaming

$\sum_{i=1}^{n} i \cdot k$ and $\sum_{j=1}^{n} j \cdot k$ are the same formula with another letter for the counter. A bound name has no meaning outside, so it may be replaced by any other one, with one exception: not by a name that is free in the body. With $k$ in place of $i$, the formula becomes $\sum_{k=1}^{n} k \cdot k$, which is something else. The free $k$ has been *captured*.

The same happens in $\int_0^x f(t)\,dt$, in "for all $x$" and in `lambda x: x + y`. Each of these binds a name, and the rules for free and bound names are the same.

### What the value depends on

If two dictionaries agree in all free names, the value is the same. This follows from the shape of the formula: it holds for numbers and names, and each larger formula only passes its free names on to its parts, apart from the counter that it sets itself. So `free` tells you exactly which arguments a function for this formula needs.

## Explanation

`{**known, i: k}` is a new dictionary with one entry more or one replaced. The entry disappears by itself when the body is done, and that is what "bound" means. A solution that writes into `known` gives wrong results as soon as a counter has the name of something outside.

The most frequent mistake in `free` is to take the counter away from everything. In $\sum_{i=1}^{i} 1$ the upper $i$ is free. Nobody should write this, but a program that puts formulas together can produce it.

Python follows the same rules in `sum(i * k for i in range(1, n + 1))`. After it, `i` is not known. After a `for` loop it is, with its last value, and that has surprised many people.

## Afterwards

<details>
<summary>What is the difference between a free and a bound name in a formula?</summary>

A free name needs a value from outside. A bound one is set by the formula itself, like the counter of a sum, and may be renamed.

</details>

<details>
<summary>When does renaming a bound name change the meaning?</summary>

When the new name is free inside of it. The free name is then captured and means the counter.

</details>

<details>
<summary>What is the value of a sum from 5 to 4?</summary>

It is 0. There is nothing to add, and 0 is what changes nothing in a sum.

</details>
