---
name: python-names-identity
title: Three rows that are one row
tags: [python, objects, identity]
difficulty: Beginner
---

## Statement

`[[0] * 3] * 3` looks like a table with three rows. Then someone writes a 1 into the first row, and it stands in all three. The outer `* 3` has not copied the row. It has tied the same row to the table three times.

```text
table ---> [ . , . , . ]
             |   |   |
             +---+---+---> [0, 0, 0]       one list, in three places
```

Write two functions. `table` is a list of lists.

`shared_rows(table)` finds such places. It returns a list of groups: the indexes of all rows that are one and the same list, for each list that stands in the table more than once. The groups come in the order in which they first appear, and rows that are only equal do not count.

`independent(table)` returns a new table with the same numbers, in which every row is a list of its own.

### Example

```python
table = [[0] * 3] * 3
table[0][1] = 7
print(table, shared_rows(table))

better = independent(table)
better[0][1] = 0
print(better, shared_rows(better))
```

```text output
[[0, 7, 0], [0, 7, 0], [0, 7, 0]] [[0, 1, 2]]
[[0, 0, 0], [0, 7, 0], [0, 7, 0]] []
```

### Rules

- A row that stands in the table only once is in no group.
- `independent` leaves the old table and its rows as they are, and the new one shares no row with it.

### Hints

<details>
<summary>Hint 1: a key for each object</summary>

A list cannot be the key of a dict. But every object has a number of its own, which `id` returns. With it as the key, a dict can collect the indexes that belong together.

</details>

<details>
<summary>Hint 2: how deep is the copy?</summary>

`list(table)` and `table[:]` make a new outer list. What stands in it? Draw it. How do you get a new list for each row?

</details>

## Theory

### Shallow and deep

Copying a list makes a new list with the *same* objects in it. For a list of numbers this is enough, because nobody can change a number. For a list of lists it is only half a copy: the outer list is new, the rows are shared. This is called a *shallow* copy. For rows of numbers, copying each row makes the copy complete. For lists in lists in lists, `copy.deepcopy` goes down as far as it takes.

### Why Python does it this way

`[row] * 3` means: a list in which this object stands three times. Python cannot know whether you wanted three copies, and a copy costs time and memory. So the rule is the same everywhere: objects are never copied unless somebody asks for it. The remedy is to make a new row for each place: `[[0] * 3 for _ in range(3)]` evaluates the inner expression three times.

## Explanation

`setdefault(id(row), [])` returns the group of this row, or makes an empty one. Dicts keep the order in which their keys came in, so the groups are in the right order.

It is safe to use `id` here, because all rows stay alive as long as the table does. A number is only given to a new object after the old one has disappeared.

The function `independent` would be wrong with `list(table)` or `table.copy()`, and a quick test would not notice: the values are equal. Only a change shows the difference.

NumPy does not have this problem for tables of numbers, since `np.zeros((3, 3))` is one block of memory. But `a[0]` there is a view, and a change in it can be seen in `a`.

## Afterwards

<details>
<summary>What is wrong with `[[0] * 3] * 3`?</summary>

The same inner list stands in all three places. A change in one row shows in all of them. `[[0] * 3 for _ in range(3)]` makes three.

</details>

<details>
<summary>What is a shallow copy?</summary>

A new outer object with the same inner objects. A change inside one of them shows in the original too.

</details>
