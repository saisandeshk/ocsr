---
name: numpy-view-vs-copy-classification
title: View or copy?
tags: [numpy, memory, indexing]
difficulty: Beginner
---

## Statement

`a[2:5]` and `a[[2, 3, 4]]` return the same numbers. The first is a view, and writing into it changes `a`. The second is a copy, and writing into it changes nothing. Whether you get one or the other depends only on what stands in the brackets, and one can tell without looking at the array.

Write `is_copy(key)`. `key` is what stands in the brackets: a single thing, or a tuple if there are commas. Return `True` if NumPy makes a copy for it, and `False` if the result is a view.

- Whole numbers, slices, `None` and `...` (the ellipsis) describe a regular pattern. Offset and strides can express it: a view.
- A list or an array, of numbers or of truth values, can pick anything in any order. As soon as one of these is in the key, NumPy collects the elements: a copy.

A helper gives you the keys as they arrive: `KEY[2:5, None]` returns the tuple `(slice(2, 5), None)`.

### Example

```python
class Key:
    def __getitem__(self, key):
        return key

KEY = Key()
for key in (KEY[2:5], KEY[[2, 3, 4]], KEY[0, ::2], KEY[:, [0, 1]], KEY[..., None]):
    print(is_copy(key), end=" ")
```

```text output
False True False True False
```

### Rules

- `True` and `False` by themselves are truth values and make a copy, although `True` is also a whole number for Python: `isinstance(True, int)` holds.
- Whole numbers of NumPy, such as `np.int64(3)`, count as whole numbers.
- For a key with whole numbers only, answer `False`, even though a full index returns a single number and no view.

### Hints

<details>
<summary>Hint 1: one case instead of two</summary>

A key is a tuple or a single thing. If you put a single thing into a tuple first, one loop does for both.

</details>

<details>
<summary>Hint 2: what is allowed?</summary>

Ask for each part whether it belongs to the harmless kinds, rather than listing all kinds that lead to a copy. `numbers.Integral` covers the whole numbers of Python and of NumPy.

</details>

## Theory

### Why there are two kinds

A view is an offset, a length and a stride for each axis. A slice changes these three numbers and is done. The positions 0, 1 and 5 have no fixed distance, so no stride can describe them, and the elements have to be collected in a new place.

### Reading and writing

For *reading*, the only difference is the memory and the time. For *writing* there is a second one, and it can surprise:

```python
a[[0, 1]] = 5         # changes a
a[[0, 1]][0] = 5      # changes nothing
```

The first line is an assignment to `a` and calls `a.__setitem__`, which writes into `a` for every kind of key. The second one first makes a copy, `a[[0, 1]]`, then writes into the copy, and throws it away. There is no error. In pandas the same mistake has a warning of its own, the `SettingWithCopyWarning`.

## Explanation

`all(…)` over the harmless kinds is short, and it is safe: if NumPy learns a new kind of index some day, it is treated as a copy.

`isinstance(True, int)` is true, since `bool` descends from `int`. So truth values must be sorted out before the whole numbers.

In a program with a real array, one asks the array: `np.shares_memory(a, b)` is exact, and `np.may_share_memory` is faster and sometimes says yes by mistake. `b.base is a` is not reliable, since a view of a view has the first array as its base.

## Afterwards

<details>
<summary>Which kinds of index give a view, and which a copy?</summary>

Slices, whole numbers, `None` and `...` give a view. A list or an array in the brackets gives a copy.

</details>

<details>
<summary>Why does `a[mask][0] = 5` not change `a`?</summary>

`a[mask]` is a copy, and the 5 is written into that. `a[np.flatnonzero(mask)[0]] = 5` writes into `a`.

</details>
