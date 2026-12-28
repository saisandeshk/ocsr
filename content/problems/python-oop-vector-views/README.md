---
name: python-oop-vector-views
title: A slice that copies nothing
tags: [python, classes, arrays, memory]
difficulty: Advanced
---

## Statement

A slice of a list is a copy. A slice of a NumPy array is not: it is a second look at the same memory, and what you write into it can be seen in the array. This is why cutting a gigabyte into rows costs nothing. Here you build it.

A `Vector` does not hold its numbers. It knows a list, its `buffer`, and three whole numbers: where it starts (`offset`), how far it is from one element to the next (`stride`), and how many there are (`length`). Element $i$ stands in the buffer at

$$\text{offset} + i \cdot \text{stride}$$

```text
buffer          0  10  20  30  40  50  60  70
v               ^   ^   ^   ^   ^   ^   ^   ^     offset 0  stride  1  length 8
w = v[1:7:2]        ^       ^       ^             offset 1  stride  2  length 3
w[::-1]             ^       ^       ^             offset 5  stride -2  length 3
```

Write the class.

- `Vector(buffer)` looks at the whole list. `Vector(buffer, offset, stride, length)` at a part of it.
- `len(v)`, and `v[i]`, also with an `i` below 0 that counts from the end. Beyond the ends it raises an `IndexError`.
- `v[i] = x` writes into the buffer.
- `v[a:b:c]` returns a new `Vector` that looks at the same buffer. Slices of slices work as well.
- `v.tolist()` returns a list with the elements, a real copy.

### Example

```python
v = Vector([0, 10, 20, 30, 40, 50, 60, 70])
w = v[1:7:2]
print(w.tolist(), (w.offset, w.stride, w.length))
back = w[::-1]
print(back.tolist(), (back.offset, back.stride, back.length))
back[0] = 99
print(w.tolist(), v.tolist())
```

```text output
[10, 30, 50] (1, 2, 3)
[50, 30, 10] (5, -2, 3)
[10, 30, 99] [0, 10, 20, 30, 40, 99, 60, 70]
```

### Rules

- A slice copies no element, however long it is.
- Slices follow the rules of Python: beyond the ends they are cut off, and `v[5:2]` is empty.
- The attributes are called `buffer`, `offset`, `stride` and `length`.

### Hints

<details>
<summary>Hint 1: one method for two things</summary>

`v[3]` calls `__getitem__(3)`, and `v[1:7:2]` calls `__getitem__(slice(1, 7, 2))`. With `isinstance(key, slice)` you can tell them apart.

</details>

<details>
<summary>Hint 2: the many cases of a slice</summary>

Missing ends, ends below 0 and ends that are too large: `slice.indices(length)` takes care of all of them and returns three numbers, start, stop and step. How many elements are between them? `len(range(start, stop, step))` knows.

</details>

<details>
<summary>Hint 3: a slice of a slice</summary>

Element $j$ of the new vector is element $\text{start} + j \cdot \text{step}$ of the old one. Put this into the formula above and sort by $j$. What are the new offset and the new stride?

</details>

## Theory

### Why three numbers are enough

A slice takes element $\text{start} + j \cdot \text{step}$ of the old vector. In the buffer, that is

$$\text{offset} + (\text{start} + j \cdot \text{step}) \cdot \text{stride} = (\text{offset} + \text{start} \cdot \text{stride}) + j \cdot (\text{step} \cdot \text{stride})$$

This has the same form as before, with a new offset and a new stride. So a slice of a slice of a slice is still three numbers. Turning the order around only makes the stride negative.

### More than one axis

A NumPy array is this idea with one stride for each axis. Element $(i, j)$ of a matrix stands at $\text{offset} + i \cdot s_0 + j \cdot s_1$. A column is a slice with the stride $s_0$. Transposing swaps the two strides and moves nothing. Even stretching an axis of length 1 is only a stride of 0: the same element again and again.

## Explanation

The class never makes a list, except in `tolist`. Its slice costs the same for ten elements as for ten million.

The danger of views is the last line of the example: writing into `back` has changed `v`. This is wanted when a function fills one row of a large matrix, and a mistake when somebody thinks he has a copy. In NumPy, `a[1:7:2]` is a view, but `a[[1, 3, 5]]`, with a list of positions, is a copy, because there is no stride that describes arbitrary positions. `np.shares_memory(a, b)` tells which one it is.

A view also keeps the whole buffer alive. If you cut ten numbers out of a gigabyte and throw the rest away, the gigabyte stays. `.copy()` lets it go.

Memory is read fastest with a stride of 1, since the processor fetches neighbors together. A sum along the wrong axis of a large matrix can take several times as long for this reason alone.

## Afterwards

<details>
<summary>What does a NumPy array need to describe a slice without copying?</summary>

The same memory, a new offset, a new stride for each axis, and the new lengths.

</details>

<details>
<summary>A vector has offset 3 and stride 2. What are they for its slice `[1::4]`?</summary>

The offset is $3 + 1 \cdot 2 = 5$, and the stride $4 \cdot 2 = 8$.

</details>

<details>
<summary>Why is `a[[1, 3, 5]]` a copy, and `a[1:7:2]` a view?</summary>

A slice always has a fixed distance between its elements, so a stride describes it. A list of positions can be anything.

</details>
