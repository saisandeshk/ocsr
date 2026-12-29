---
name: logic-one-gate
title: Every table can be made from a single word (NAND)
tags: [logic, truth tables, circuits]
difficulty: Intermediate
---

## Statement

A processor makes all its decisions with a few kinds of tiny circuits. In fact one kind is enough: a gate that says "not both". Out of it one can build every rule that there is, however wild. To see why, start at the end: with a table that says what should come out, and no formula.

A formula is a name such as `"P"`, or a tuple:

| written | true if |
| --- | --- |
| `("not", a)` | `a` is false |
| `("and", a, b)` | both are true |
| `("or", a, b)` | at least one is true |
| `("if", a, b)` | `a` is false or `b` is true |
| `("nand", a, b)` | not both are true |

The rows of a table stand in the usual order. All are true in the first row, and the last name changes fastest: for `["P", "Q"]` they are TT, TF, FT, FF.

- `column(formula, names)` returns the last column of the truth table: a list of $2^n$ values `True` or `False` for $n$ names.
- `from_column(column, names)` returns a formula with this column, made of `"not"`, `"and"`, `"or"` and the names.
- `only_nand(formula)` returns a formula with the same column as `formula`, made of `"nand"` and the names only.

### Example

A majority of three is written down as a table and turned into a formula. Then "not" and "or" become gates of one kind.

```python
names = ["P", "Q", "R"]
print(column(("if", "P", "Q"), ["P", "Q"]))
majority = [True, True, True, False, True, False, False, False]
f = from_column(majority, names)
print(column(f, names) == majority, column(only_nand(f), names) == majority)
print(only_nand(("not", "P")))
print(column(("nand", ("nand", "P", "P"), "Q"), ["P", "Q"]))
```

```text output
[True, False, True, True]
True True
('nand', 'P', 'P')
[True, True, False, True]
```

### Rules

- Any formula with the right column is accepted, however long it is. It uses names from `names` only.
- `names` has 1 to 6 different names. The formula need not contain all of them, and `column` still has $2^n$ entries.
- `from_column` also works for a column that is never true, and for one that is always true.
- The arguments are not changed.

### Hints

<details>
<summary>Hint 1: describe one row</summary>

For three names, which formula is true in the row T, F, T and in no other one? And which one is true in this row and in a second one, and nowhere else?

</details>

<details>
<summary>Hint 2: nothing to describe</summary>

If the column is never true, there is no row to begin with. Which short formula with one name is never true?

</details>

<details>
<summary>Hint 3: "not both" with itself</summary>

When is "not both `a` and `a`" true? This gives you "not". "And" is the opposite of "not both". For "or", ask when `a` or `b` is *false*.

</details>

## Theory

### Why a table is enough

For each row that should be true, take the formula that says exactly "we are in this row": each name that is true there, and "not" before each one that is false, all joined by "and". Join these with "or". The result is true in the chosen rows and in no other. So every column whatsoever has a formula with "not", "and" and "or". This form is called the *disjunctive normal form*.

There are $2^{2^n}$ different columns for $n$ names: 16 for two, 256 for three, and more than $10^{19}$ for six.

### Why one word is enough

If each of the three words can be expressed by "nand", then all formulas can. Write $a \uparrow b$ for "not both".

$$\neg a = a \uparrow a \qquad a \wedge b = \neg(a \uparrow b) \qquad a \vee b = (\neg a) \uparrow (\neg b)$$

The last one says: $a$ or $b$ is false only if both are false. And $a \rightarrow b$ is false only if $a$ is true and $b$ is false, so it is $a \uparrow (\neg b)$, with two gates.

"And" and "or" alone do not suffice. If all names are true, whatever one builds from these two is true. So "not" can never be among it.

## Explanation

`product((True, False), repeat=n)` produces the rows in the order that is asked for. The first name changes slowest.

A formula made from its table is long: up to $n \cdot 2^n$ names. For seven inputs this is a page, and for forty it is hopeless. Programs that design chips look for the shortest circuit with the same table, and that is a hard problem. To find out whether two formulas have the same column at all is one, too: see [whether two circuits compute the same](complexity-circuit-to-sat).

In the solution, "not" uses its part twice. The formula doubles in length with each "not", while in a circuit one wire goes to both inputs, and nothing is doubled. This is why circuits are counted in gates and not in letters.

That "nand" is enough was published by Henry Sheffer in 1913. The first computers that landed on the moon were built from a single kind of gate, "nor", which can do the same.

## Afterwards

<details>
<summary>How do you get a formula from a truth table?</summary>

For each row that is true, write the names that are true and "not" before the others, joined by "and". Join these rows by "or".

</details>

<details>
<summary>How do you make "not", "and" and "or" from "nand" alone?</summary>

Not a is a nand a. And is the "not" of a nand b. Or is (not a) nand (not b).

</details>

<details>
<summary>Why can "and" and "or" alone not make every table?</summary>

If all inputs are true, everything built from them is true. A table with false in its first row is out of reach.

</details>
