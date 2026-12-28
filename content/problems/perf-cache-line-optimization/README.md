---
name: perf-cache-line-optimization
title: Why 14 bytes take 24, and one field reads them all
tags: [performance, caches, c]
difficulty: Intermediate
---

## Statement

In C, the fields of a `struct` stand in memory in the order in which they were written, but not always side by side. The processor wants a number of 8 bytes at an address that is divisible by 8, one of 4 bytes at a multiple of 4, and so on. So the compiler leaves gaps. The order of the fields decides how many, and in an array of a million of them, that is megabytes.

A field is a pair `(name, size)`, with a size of 1, 2, 4 or 8. Write three functions.

- `layout(fields)` returns the pair of a dictionary, name to first byte, and the size of the whole struct. Each field stands at the lowest free address that is divisible by its size. At the end the struct is filled up until its size is divisible by that of its largest field, so that in an array the next one fits as well.
- `tight(fields)` returns the same fields as a list in an order that needs the least memory. Among fields of equal size the order stays.
- `lines_read(n, size, at, line=64)`: an array has `n` structs of `size` bytes, and the program goes through it and reads one field, which begins at byte `at` of each struct. How many lines of the cache does it need? The array begins at the start of a line.

### Example

A particle with three small fields and two large ones, first in the order in which one would write it down.

```python
particle = [("alive", 1), ("x", 8), ("kind", 1), ("id", 4)]
print(layout(particle))
print(layout(tight(particle)))
places, size = layout(particle)
print(lines_read(1000, size, places["id"]), lines_read(1000, 4, 0))
```

```text output
({'alive': 0, 'x': 8, 'kind': 16, 'id': 20}, 24)
({'x': 0, 'id': 8, 'alive': 12, 'kind': 13}, 16)
375 63
```

The last line compares two ways to go through the numbers of 1,000 particles: in an array of structs, and in an array that holds nothing but these numbers.

### Rules

- There is at least one field, and all names are different.
- The list that is passed in is not changed.
- `at` is a place that `layout` can give, so no field lies across the border of two lines.

### Hints

<details>
<summary>Hint 1: the next multiple</summary>

`-at % size` is how many bytes are missing until `at` is divisible by `size`. It is 0 if none are.

</details>

<details>
<summary>Hint 2: which order leaves no gap inside?</summary>

After a field of 8 bytes, every address that comes next is divisible by 4. After one of 4 bytes, it is divisible by 2.

</details>

<details>
<summary>Hint 3: count lines</summary>

The line of an address is `address // line`. If several structs lie in one line, it is fetched only once.

</details>

## Theory

### Why the largest first

If the fields stand in falling size, each one begins at an address that is divisible by its own size, because it follows only larger ones, whose sizes are multiples of its own. So there is no gap in the middle, and only the end is filled up. No order can do better: the size has to be a multiple of the largest field, and this is the smallest multiple that has room for all.

### An array of structs, or a struct of arrays

The memory delivers whole lines of 64 bytes. If a loop reads one field of 4 bytes in each struct of 24, it uses 4 of 24 bytes that were fetched. In an array of its own, the same field fills every line completely, and one line brings 16 numbers.

## Explanation

The function does what the compiler does. In C you can check it with `offsetof` and `sizeof`, and in Python with `ctypes.Structure`, against which the tests compare. C never changes the order on its own, since programs rely on it when they write structs to a file or to a device. Rust does, unless one writes `#[repr(C)]`.

Whether an array of structs or a struct of arrays is better depends on the loop. If it needs all fields of one particle, they come in one line. If it needs one field of all particles, the second way is several times faster, and only then can the vector instructions of the processor take 8 or 16 numbers at once. A table of pandas and the format Parquet keep columns together for this reason.

## Afterwards

<details>
<summary>In which order should the fields of a struct stand, to waste no memory?</summary>

The largest first. Then every field begins at a multiple of its size without a gap, and only the end is filled up.

</details>

<details>
<summary>Why is a loop over one field of a million structs slow?</summary>

The memory delivers lines of 64 bytes. In an array of structs most of each line are other fields that nobody asked for. In an array of its own, each line is full of what the loop needs.

</details>
