---
name: python-iteration-generator-expressions-vs-comprehensions
title: Round brackets, square brackets
tags: [python, iteration, generators]
difficulty: Beginner
---

## Statement

`[len(line) for line in lines]` makes a list of all lengths. `(len(line) for line in lines)`, with round brackets, makes none. It is a walker that computes each length at the moment when somebody asks for it. If you only want the sum, the list was made for nothing. If you only want to know whether there *is* a long line, most of the work was for nothing too.

Write three functions about the lines of a file. `lines` can be walked through once, like an open file, and may be longer than your memory.

- `total_length(lines)` returns the number of characters of all lines together.
- `has_long_line(lines, limit)` returns whether a line has more than `limit` characters. It reads no further than the first such line.
- `first_with(lines, word)` returns the first line that contains `word`, or `None`. It also reads no further than it has to.

### Example

```python
lines = ["load the data", "error: no such file", "retry", "error: disk full"]
print(total_length(lines), has_long_line(lines, 15), has_long_line(lines, 40))
print(first_with(lines, "error"))
print(first_with(lines, "warning"))
```

```text output
53 True False
error: no such file
None
```

### Rules

- Never hold more than one line at a time: no list of lines and no list of lengths.
- An empty line is a line. `first_with(lines, "")` returns the first line, even if it is empty.

### Hints

<details>
<summary>Hint 1: who can work with a walker?</summary>

`sum`, `max`, `any`, `all`, `next` and many others take anything that one can walk through. If the round brackets stand alone in a call, one pair is enough: `sum(len(x) for x in …)`.

</details>

<details>
<summary>Hint 2: stop early</summary>

`any` returns `True` at the first true value and does not look at the rest. But it can only save work that has not been done yet. What happens before `any` runs, if you hand it a list?

</details>

<details>
<summary>Hint 3: the first one, or nothing</summary>

`next(walker, default)` returns the next value, or the default if there is none.

</details>

## Theory

### Now or later

A list comprehension does all of its work at once and keeps the results. A generator expression does nothing at once. It remembers the recipe and the source, and does one step per question.

For a sum over a million numbers, the list takes about 8 megabytes for the places alone, the generator some two hundred bytes. The time is about the same. If the results are needed more than once, or if you want `len` or `[i]`, the list is the right choice.

### A trap that comes from *later*

A generator expression looks up its names when it runs, not when it is written:

```python
limit = 10
long = (x for x in lines if len(x) > limit)
limit = 1000
```

`long` now works with 1000. Only the outermost source, `lines`, is fixed at the beginning.

## Explanation

`any([len(line) > limit for line in lines])` is right, and it reads the whole file. The square brackets are two characters that cost everything `any` could save. Tools such as Ruff point this out.

`next((line for line in lines if word in line), None)` needs its own round brackets, because there is a second argument.

Asking for the first match with a `for` loop and `return line` is as good and sometimes clearer. Both stop at the match.

## Afterwards

<details>
<summary>What is the difference between `[f(x) for x in xs]` and `(f(x) for x in xs)`?</summary>

The first computes everything at once and keeps it in a list. The second computes one value each time somebody asks, and keeps nothing.

</details>

<details>
<summary>What is wrong with `any([check(x) for x in xs])`?</summary>

The list is complete before `any` starts, so `check` runs for all. Without the square brackets, it stops at the first hit.

</details>

<details>
<summary>How do you get the first item that fits, or None?</summary>

`next((x for x in xs if fits(x)), None)`

</details>
