---
name: sys-c-precedence
title: What does C make of a & 1 == 0? (precedence)
tags: [C, parsing, expressions]
difficulty: Intermediate
---

## Statement

`if (flags & 1 == 0)` looks like a test of the last bit. C reads it as `flags & (1 == 0)`, which is always 0. No error appears, and the branch is never taken. To see such things, one has to see the brackets that C puts in.

These are the operators with two sides, from those that bind most tightly to those that bind least. Operators in one line are applied from left to right: `10 - 4 - 3` is `(10 - 4) - 3`.

| level | operators |
| --- | --- |
| 10 | `*` `/` `%` |
| 9 | `+` `-` |
| 8 | `<<` `>>` |
| 7 | `<` `<=` `>` `>=` |
| 6 | `==` `!=` |
| 5 | `&` |
| 4 | `^` |
| 3 | `\|` |
| 2 | `&&` |
| 1 | `\|\|` |

`-`, `!` and `~` in front of a value bind more tightly than all of these.

A *tree* is a whole number, a name, a pair `("-", tree)` for an operator in front, or a triple `("+", left, right)`. Write three functions.

- `parse(text)` returns the tree of an expression.
- `brackets(tree)` writes it with a pair of round brackets around every operation: `(a & (1 == 0))`, `(-x)`.
- `value(tree, names)` computes it as C does. `names` is a dictionary with the values of the names.

### Example

```python
for text in ("a & 1 == 0", "1 << 2 + 3", "-a % 3", "a < b < c"):
    tree = parse(text)
    print(brackets(tree), "=", value(tree, {"a": 7, "b": 5, "c": 3}))
print(parse("n != 0 && 10 / n > 2"))
```

```text output
(a & (1 == 0)) = 0
(1 << (2 + 3)) = 32
((-a) % 3) = -1
((a < b) < c) = 1
('&&', ('!=', 'n', 0), ('>', ('/', 10, 'n'), 2))
```

`7 < 5 < 3` is true in C: `7 < 5` gives 0, and 0 is smaller than 3.

### Rules

- `brackets` puts one blank on both sides of an operator with two sides, and none behind one in front. Around the whole there are brackets too, but none around a single number or name.
- Comparisons, `!`, `&&` and `||` give the number 1 or 0. Everything that is not 0 counts as true.
- `/` cuts off toward zero: `-7 / 2` is `-3`. The remainder fits to it, so that `(a / b) * b + a % b` is `a`. Hence `-7 % 2` is `-1`.
- `&&` and `||` look at the right side only if the left one does not decide. So `n != 0 && 10 / n > 2` is 0 for `n = 0`.
- A division by 0 that is really done raises a `ZeroDivisionError`.
- The text is a correct expression. It may contain round brackets, and blanks or none between the parts. All values are small, so nothing overflows.
- `tokens` cuts a text into numbers, names, operators and brackets, and `LEVEL` holds the table. Both are in the starter.

### Hints

<details>
<summary>Hint 1: the smallest piece</summary>

Write a function that reads one *operand*: a number, a name, an operator in front with its operand, or a bracket with a whole expression inside. What does it have to do with the position in the list of tokens?

</details>

<details>
<summary>Hint 2: only operators that bind at least this tightly</summary>

Let `expression(least)` read an operand, and then go on as long as the next operator has a level of `least` or more. With which `least` do you read the right side, so that `10 - 4 - 3` begins on the left?

</details>

<details>
<summary>Hint 3: Python rounds the other way</summary>

`-7 // 2` is `-4` in Python. Divide the absolute values, and put the sign back afterwards.

</details>

## Theory

### Why & stands so low

In the first years of C there was no `&&`. One wrote `if (a == b & c == d)`, and `&` had to bind less tightly than `==` for that. When `&&` arrived, enough programs were written that nobody wanted to move `&`. Dennis Ritchie described this later as a mistake that had come to stay. Go and Python put `&` above the comparisons.

### One function for all levels

A grammar for this table would have ten rules, one for each level, and each would call the next. The method here needs one function with a number as its argument, and is called *precedence climbing*. The operand is read first. Then an operator is accepted only if it is at least as tight as the caller asked for. For the right side one asks for one level more, so an operator of the same line is left for the caller, and the left pair comes together first. For an operator that groups from the right, like `=`, one would ask for the same level.

## Explanation

The tree holds no brackets. They have done their work when the tree is built, and `brackets` puts them back where the tree has a branch.

`value` treats `&&` and `||` before it looks at the right side. A version that first computes both sides and then combines them is right for all numbers and wrong for `n != 0 && 10 / n > 2`, which crashes.

Compilers know the traps of this table. `gcc -Wall` warns about `a & 1 == 0` and about `a < b < c`, and suggests brackets. The rule that most people follow is to learn five lines of the table, the arithmetic, the comparisons, `&&` and `||`, and to put brackets around everything with bits.

C lets a compiler compute the two sides of `+` or `<` in any order. Only `&&`, `||`, `?:` and the comma fix the order.

## Afterwards

<details>
<summary>How does C read if (flags & 4 != 0), and what is meant?</summary>

As `flags & (4 != 0)`, which is `flags & 1`. Meant is `(flags & 4) != 0`: the comparison binds more tightly than `&`.

</details>

<details>
<summary>What are -7 / 2 and -7 % 2 in C?</summary>

-3 and -1. The division cuts off toward zero, and the remainder has the sign of the left side.

</details>

<details>
<summary>What does && guarantee that & does not?</summary>

The left side is computed first, and the right side only if the left one is not 0. So the left one can protect the right one from a division by 0 or a bad pointer.

</details>
