---
name: python-lists-searching-sorting
title: Sort by two things, one of them backward
tags: [python, lists, sorting]
difficulty: Intermediate
---

## Statement

A list of results shall begin with the most points, and among equal points the names shall go from A to Z. `sort` can go up or down, but not up and down in the same call. With numbers there is a trick: sort by `(-points, name)`. For texts there is no minus. And one row without points brings everything to a halt, because `None` cannot be compared with a number.

Write `sort_by(rows, *columns)`. Each row is a dictionary. `columns` are names of columns, the most important one first. A minus in front of a name, such as `"-points"`, means from the largest to the smallest. Return a new list.

### Example

```python
rows = [
    {"name": "Mia", "team": "red", "points": 7},
    {"name": "Ben", "team": "red", "points": None},
    {"name": "Zoe", "team": "blue", "points": 9},
    {"name": "Ada", "team": "blue", "points": 7},
]
for columns in (["-points", "name"], ["points", "-name"], ["-team"]):
    print(columns, [row["name"] for row in sort_by(rows, *columns)])
```

```text output
['-points', 'name'] ['Zoe', 'Ada', 'Mia', 'Ben']
['points', '-name'] ['Mia', 'Ada', 'Zoe', 'Ben']
['-team'] ['Mia', 'Ben', 'Zoe', 'Ada']
```

In the last line, the two of each team stand in the order that they had before.

### Rules

- Rows that agree in all columns keep the order that they have in `rows`, also in a column that goes backward.
- A row with `None` in a column comes behind all others there, whether the column goes up or down.
- The values of a column are all numbers or all texts, apart from `None`. Texts are compared as Python does it.
- `rows` and the dictionaries in it are not changed. The new list holds the same dictionaries, not copies. Without any column, it has the old order.

### Hints

<details>
<summary>Hint 1: several sorts, one after the other</summary>

Python's sort is *stable*: what is equal keeps its order. So a list that is sorted by name, and then by points, still has the names in order among equal points. With which column do you have to begin?

</details>

<details>
<summary>Hint 2: down, and still stable</summary>

`sorted(…, reverse=True)` keeps the order of equal rows. `sorted(…)[::-1]` turns them around as well.

</details>

<details>
<summary>Hint 3: where None goes</summary>

A key can be a pair. Python compares the first parts, and looks at the second ones only if those are equal. Let the first part say whether there is a value. What has to change in it if the sort goes backward?

</details>

## Theory

### Why the least important column comes first

Let the last sort be by points. Two rows with different points are in the right order after it, whatever was before. Two rows with equal points stay as they stood, that is, as the sort before has left them: by name. The same argument holds one step further back, and so on. So the sort that comes last decides first.

This is how a pile of letters is sorted by hand: by day, then by month, then by year. It is also what happens if you click on one column of a table after the other, provided that the program sorts in a stable way.

## Explanation

One sort per column costs $k$ sorts instead of one. Python's sort recognizes pieces that are in order already, so the later ones are often fast.

If all columns go in the same direction, a single sort with a tuple as the key is the better way: `key=lambda row: (row["team"], row["name"])`. With numbers, the minus works too.

The pair as a key does two things at once. It moves the empty ones to the end, and it keeps Python from comparing `None` with a number: where the first parts differ, the second ones are never looked at. Where both are `None`, they are equal.

pandas does the same with `df.sort_values(["points", "name"], ascending=[False, True])`. Missing values go last there too, in both directions. With a single column its default is *not* stable, and one has to ask for it with `kind="stable"`. In SQL, `ORDER BY points DESC, name` says it directly, and where empty values go depends on the database.

## Afterwards

<details>
<summary>What does it mean that a sort is stable, and what is it good for?</summary>

Equal elements keep the order that they had. So one can sort by several things, one after the other, beginning with the least important one.

</details>

<details>
<summary>What is the difference between <code>sorted(x, key=f, reverse=True)</code> and <code>sorted(x, key=f)[::-1]</code>?</summary>

Both go from the largest to the smallest. The first keeps equal elements in their old order, the second turns them around.

</details>

<details>
<summary>How do you sort numbers downward and names upward in a single call?</summary>

With the key `(-number, name)`. For two texts that go in different directions, sort twice.

</details>
