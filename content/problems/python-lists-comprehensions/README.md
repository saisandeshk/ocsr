---
name: python-lists-comprehensions
title: The value that got lost in the zip
tags: [python, lists, comprehensions]
difficulty: Beginner
---

## Statement

A table comes as a list of rows, and the names of its columns stand in a list of their own. `dict(zip(header, row))` makes a dictionary of a row. If a row is one value short, because somebody forgot a comma, `zip` stops at the shorter of the two and says nothing. The dictionary has one entry less, and all that stands behind the gap may be under the wrong name.

Write two functions. `header` is a list of names that are all different, `rows` a list of lists.

- `records(header, rows)` returns a list with one dictionary for each row, from the name of a column to the value.
- `columns(header, rows)` returns one dictionary from the name of each column to the list of its values, from the first row to the last.

If a row does not have exactly as many values as there are columns, both raise a `ValueError` whose text contains the number of the row, counted from 1.

### Example

Bo's row has no city. The first line shows what `zip` makes of it.

```python
header = ["name", "city", "age"]
print(dict(zip(header, ["Bo", 41])))
rows = [["Ada", "Oslo", 36], ["Cy", "Rome", 29]]
print(records(header, rows)[1])
print(columns(header, rows))
try:
    columns(header, rows + [["Bo", 41]])
except ValueError as problem:
    print("ValueError:", "3" in str(problem))
```

```text output
{'name': 'Bo', 'city': 41}
{'name': 'Cy', 'city': 'Rome', 'age': 29}
{'name': ['Ada', 'Cy'], 'city': ['Oslo', 'Rome'], 'age': [36, 29]}
ValueError: True
```

### Rules

- Without any rows, `records` returns an empty list, and `columns` still has every column, each with an empty list.
- A row that is too long is an error as well.
- `header` and `rows` are not changed.

### Hints

<details>
<summary>Hint 1: who counts along?</summary>

To name the row in the error, you need its number. `enumerate(rows, 1)` counts from 1.

</details>

<details>
<summary>Hint 2: from rows to columns</summary>

`zip(*rows)` turns a table on its side: it hands over all rows as separate arguments, and takes the first value of each, then the second, and so on. What does it return if there is no row? If you begin with the names in `header` instead, this case takes care of itself.

</details>

## Theory

### zip, and the star in front of the rows

`zip(a, b, c)` returns the first items of all three, then the second ones, until one of them has no more. The star in `f(*rows)` hands over the items of a list as single arguments. So `zip(*rows)` is `zip(rows[0], rows[1], …)`, and its first result holds the first value of each row, that is, the first column.

```text
rows            zip(*rows)
1  2  3         (1, 4)
4  5  6         (2, 5)
                (3, 6)
```

Used twice, it gives the rows back, as tuples. Two things get lost on the way without a word. If a row is short, *all* columns behind its end are gone, for every row. And a table without rows has no columns any more.

## Explanation

Since Python 3.10, `zip(header, row, strict=True)` raises a `ValueError` if the lengths differ. Use it wherever two lists belong together item by item: names and weights, inputs and labels, questions and answers. It says which argument is too short, but not which row of your table it was. For whoever has to repair a file with 50,000 lines, that is the only thing that matters.

If the shorter one is to be filled up, there is `itertools.zip_longest`.

The comprehension in `columns` goes over the *names* and collects one list for each. A comprehension with two loops, `[x for row in rows for x in row]`, reads like the loops written below each other: the outer one stands first.

## Afterwards

<details>
<summary>What does <code>zip</code> do with lists of different lengths?</summary>

It stops at the end of the shortest one, without an error. With `strict=True` it raises a `ValueError`.

</details>

<details>
<summary>What does <code>zip(*rows)</code> return?</summary>

The columns of the table, as tuples. For no rows at all it returns nothing, so the columns are gone.

</details>

<details>
<summary>In which order do you read <code>[x for row in rows for x in row]</code>?</summary>

From left to right like loops written below each other: for each row, and in it for each x. The value that is collected stands in front.

</details>
