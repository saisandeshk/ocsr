---
name: numpy-views-ownership
title: Ten numbers that hold a gigabyte
tags: [numpy, memory]
difficulty: Intermediate
---

## Statement

A program reads a table of a gigabyte, takes a column of ten numbers for later, and forgets the rest. The memory does not get free. The column is a view, a view needs the memory it looks at, and so ten numbers keep a gigabyte alive.

An array that does not own its memory has an attribute `base`: the object that does. For an array with memory of its own, `base` is `None`.

Write two functions.

`held(a)` returns how many bytes `a` keeps alive: the size of the array that owns the memory in the end, or the size of `a` itself if it owns its memory.

`slim(a)` returns an array with the same numbers that does not waste memory: `a` itself if it needs at least half of what it holds, and otherwise a copy.

### Example

```python
table = np.zeros((1000, 1000))
column = table[:10, 3]
print(column.nbytes, held(column), held(table))

small = slim(column)
print(held(small), small is column, slim(table) is table)
```

```text output
80 8000000 8000000
80 False True
```

### Rules

- A view of a view of a view leads to the array that owns the memory.
- Numbers are counted with `nbytes`, the number of elements times the bytes of each.
- `slim` never changes its input.

### Hints

<details>
<summary>Hint 1: up the chain</summary>

Go on to `a.base` as long as there is one that is itself an array. What stands at the end?

</details>

<details>
<summary>Hint 2: what a base can be</summary>

`np.frombuffer(b"…")` makes an array on the memory of a `bytes` object. Its `base` is no array and has no `nbytes`. The last *array* in the chain is then what you can measure.

</details>

## Theory

### Who keeps whom alive

Python frees an object when nobody refers to it any more. A view refers to its base. So as long as the small view exists, the large array exists, even if no name in your program leads to it. This is right: otherwise the view would look at memory that belongs to somebody else by now.

### When it matters

In a loop over files that keeps `features = table[:, :5]` of each, all tables stay in memory, and after some hundred files the program is killed. The values are right, there is no message, and a look at the variables shows nothing suspicious. `.copy()` at this place solves it.

The other way round, a copy without need costs time and doubles the memory for a moment. Hence the rule with the half: a view of almost everything is better left as it is.

## Explanation

NumPy shortens the chain by itself in most cases: for `b = a[1:]` and `c = b[1:]`, `c.base` is `a` and not `b`. But not in all, for instance with subclasses such as `np.memmap`. The loop covers both.

`a.nbytes * 2 >= held(a)` is the question whether at least half is needed.

A PyTorch tensor has the same trap: `x[:, 0]` shares its storage with `x`. When it is saved with `torch.save`, the *whole* storage is written to the file, a gigabyte for ten numbers. `x[:, 0].clone()` helps.

## Afterwards

<details>
<summary>You keep a small slice of a large array and delete the array. What happens to its memory?</summary>

It stays, because the slice is a view and needs it. A copy of the slice lets it go.

</details>

<details>
<summary>What is `a.base`?</summary>

The object whose memory `a` looks at. For an array with memory of its own, it is `None`.

</details>
