---
name: sys-jump-table
title: A switch that asks only once (jump tables)
tags: [machine code, compilers, C]
difficulty: Intermediate
---

## Statement

A `switch` with 200 cases could ask 200 questions. If the values lie close together, the compiler does something else: it puts the addresses of the cases into an array, uses the value as an index, and jumps to the address it finds there. One comparison is enough for any number of cases.

A `switch` is given as a list of cases in the order of the source, `(values, code)`: the list of the values that lead there, and the name of its code. The *default* is a name of its own.

Write three functions.

- `table(cases, default)` returns the triple `(low, high, targets)`: the smallest and the largest value, and the list of names for all values from `low` to `high`, with `default` in the gaps.
- `jump(x, low, high, targets, default)` returns the name to which a value leads. The machine subtracts `low` first, in 32 bits and without a sign, so that *one* comparison catches the values on both sides. Do the same: compute `(x - low) % 2**32` and compare once.
- `plan(cases, density=0.4)` decides for a `switch` with values far apart. Sort all values. Take as many as possible from the left for a table, then as many as possible from the rest, and so on. A group of values may be one table if it has at least 4 values and if they fill at least the part `density` of the range from the smallest to the largest. If no group of 4 or more begins at the first value that is left, this value alone is one comparison. Return the list of the groups, each a list of values.

### Example

```python
cases = [([100], "A"), ([102, 103], "B"), ([106], "C")]
low, high, targets = table(cases, "other")
print(low, high, targets)
print([jump(x, low, high, targets, "other") for x in (99, 100, 101, 103, -5)])
print(plan([([1, 2, 3, 5, 6, 1000, 5000, 5001, 5002, 5003], "A")]))
```

```text output
100 106 ['A', 'other', 'B', 'B', 'other', 'other', 'C']
['other', 'A', 'other', 'B', 'other']
[[1, 2, 3, 5, 6], [1000], [5000, 5001, 5002, 5003]]
```

A single table for the last `switch` would have 5,003 entries, and 4,993 of them would say "other".

### Rules

- No value occurs twice. The cases may stand in any order, and their values too. There is at least one value.
- Values and `x` are `int` of 32 bits, and may be negative.
- `jump` compares exactly once with a number, and never looks at a place that the list does not have.
- In `plan`, a group is always a run of neighbors in the sorted list. Of all the ends that fulfill the condition, the last one counts, even if shorter groups in between do not fulfill it.
- The range from $a$ to $b$ has $b - a + 1$ values.

### Hints

<details>
<summary>Hint 1: a dictionary first</summary>

Turn the cases into a dictionary from the value to the name. `get` with a second argument fills the gaps.

</details>

<details>
<summary>Hint 2: what becomes of a number that is too small?</summary>

`99 - 100` is `-1`. As an unsigned number of 32 bits this is 4,294,967,295. How does that compare with `high - low`?

</details>

<details>
<summary>Hint 3: the last end that fits</summary>

For a start `i`, go through all ends `j` from the last one down to `i + 3`, and stop at the first one that fulfills the condition.

</details>

## Theory

### What it costs

With a chain of comparisons, $n$ cases take up to $n$ questions. With a tree of comparisons, which compilers build for values far apart, it is about $\log_2 n$. The table takes a subtraction, one comparison, a read and a jump, for any $n$. In exchange it needs memory for the whole range, 4 or 8 bytes for each value in it.

One more cost cannot be seen in the listing: the processor has to guess where an indirect jump leads before the address is read. If the values come in an irregular order, it guesses wrong often, and each wrong guess costs some 15 to 20 cycles.

## Explanation

The single comparison is the neat part. `x < low || x > high` would be two. The subtraction moves the range to 0, and everything below it becomes a very large unsigned number. In a listing it looks like this:

```text
subl  $100, %edi
cmpl  $6, %edi
ja    .Ldefault
```

A `ja` behind a subtraction, and then a jump through a register or through memory, is the mark of a `switch`.

Whoever forgets the comparison reads behind the end of the table, and jumps to whatever number stands there. So a table without this check is not only wrong but dangerous.

`gcc` uses a table from 5 values on by default on x86-64, and `clang` from 4. How full it has to be is a choice of each compiler, and depends on whether it aims at speed or at size. For cases that only return constants there is an even shorter way: `gcc` puts the results into an array, and needs no jump at all.

The interpreter of Python has the same problem at its heart: one `switch` over about 200 kinds of instructions, executed for each of them.

## Afterwards

<details>
<summary>How does one comparison check that a value lies between low and high?</summary>

Subtract `low` and compare the result, as an unsigned number, with `high - low`. A value below `low` becomes a very large number.

</details>

<details>
<summary>When does a compiler not use a jump table for a switch?</summary>

If there are few cases, or if their values lie far apart. The table would consist mostly of gaps. It then uses comparisons, mostly as a tree.

</details>
