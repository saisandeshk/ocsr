---
name: sys-typed-pointers
title: The same brackets, and one more read (arrays and pointers)
tags: [C, pointers, memory]
difficulty: Intermediate
---

## Statement

`m[1][2]` and `t[1][2]` look alike. If `m` is an array of arrays, the compiler works out one address and is there. If `t` is an array of pointers, the program first has to read an address from the memory, and then goes on from there. The types decide which of the two happens, and nothing in the expression shows it.

A type is written as one of

- `"char"`, `"int"` or `"long"`, with 1, 4 and 8 bytes,
- `("array", n, kind)`: `n` elements of this kind, one behind the other,
- `("pointer", kind)`: an address of something of this kind, 8 bytes, the least significant byte first.

So `int m[3][4]` has the type `("array", 3, ("array", 4, "int"))`, and `int *t[3]` has the type `("array", 3, ("pointer", "int"))`.

Write three functions.

- `size_of(kind)` returns the number of bytes.
- `move(address, kind, i)` returns the address that `p + i` has in C, for a pointer `p` to something of this kind at this address. It lies `i` elements further, and not `i` bytes.
- `locate(memory, address, kind, indices)` follows an expression like `x[i][j]`, where `x` is a variable of type `kind` at `address`. For an array, an index leads to an element behind its start. For a pointer, the address it holds is read from `memory` first, and the index counts from there. Return the triple of the address of the element, its type, and the list of the addresses at which a pointer was read, in their order.

### Example

```python
grid = ("array", 3, ("array", 4, "int"))
table = ("array", 3, ("pointer", "int"))
memory = bytearray(120)
for row, start in enumerate((80, 40, 60)):  # where the rows of the table lie
    memory[8 * row : 8 * row + 8] = start.to_bytes(8, "little")
print(size_of(grid), size_of(table))
print(locate(memory, 40, grid, [1, 2]))
print(locate(memory, 0, table, [1, 2]))
print(locate(memory, 40, grid, [0, 6]))
```

```text output
48 24
(64, 'int', [])
(48, 'int', [8])
(64, 'int', [])
```

The last line asks for column 6 of a row with 4 columns, and gets element `[1][2]`. C computes the address, and nobody looks at the length.

### Rules

- `memory` is a `bytes` or a `bytearray`, and its index is the address. It is not changed.
- An index may be negative or too large. The address is computed all the same.
- No indices give the address and the type of the variable itself, and an empty list.
- With fewer indices than dimensions, the result is a row: an array, or a pointer that has not been read yet.
- An index on a `"char"`, `"int"` or `"long"` raises a `TypeError`.
- Only pointers that are followed are read, and nothing is read for an array.

### Hints

<details>
<summary>Hint 1: how far apart are two elements?</summary>

As far as one element is large. For the rows of `grid`, an element is a whole row. `size_of` calls itself for the inner type.

</details>

<details>
<summary>Hint 2: one step for one index</summary>

Keep an address and a type, and go through the indices. Each step replaces both. What does a pointer change about the address before the step, and what does an array?

</details>

<details>
<summary>Hint 3: eight bytes to an address</summary>

`int.from_bytes(some_bytes, "little")` does it.

</details>

## Theory

### One formula, used twice

In C, `a[i]` is only another way to write `*(a + i)`. For an array of arrays with $C$ columns and elements of $s$ bytes this gives

$$\text{address}(m[i][j]) = m + i \cdot (C \cdot s) + j \cdot s = m + (i \cdot C + j) \cdot s$$

The number of rows does not occur in it, and the number of columns does. That is why a function that takes a grid has to say `int m[][4]`: the first length may be missing, and the second one not.

### What the extra read costs, and what it buys

With a table of pointers each row lies where it wants to. Rows can have different lengths, be exchanged by changing two addresses, and be missing. The price is 8 bytes for each row and one more read, which has to be finished before the element can be read. If the address is not in the cache, that alone can take longer than a hundred additions.

## Explanation

Array and pointer differ in one line of the solution: the one that replaces the address by what is stored there. Everything else is the same, and so are the brackets in C.

The confusion comes from the fact that the *name* of an array turns into the address of its first element in most places. So `int *p = row` works, and `p[2]` and `row[2]` give the same number. But `p` is a variable of 8 bytes that has to be read, and `row` is only a place. `sizeof` shows it: 8 for the one, 16 for the other.

A wrong declaration brings it to light. If one file defines `int row[4]` and another one says `extern int *row`, the second one reads the first 8 bytes of the numbers and takes them for an address. The linker does not notice, because it knows names and no types.

NumPy stores a grid as one block, as `m` does, and a list of lists in Python is a table of pointers like `t`.

## Afterwards

<details>
<summary>By how many bytes does p + 3 lie behind p if p is a pointer to int?</summary>

By 12. Adding to a pointer counts in elements, and an `int` has 4 bytes.

</details>

<details>
<summary>How often is memory read for m[1][2], if m is an array of arrays, and how often if it is an array of pointers?</summary>

Once for the array of arrays: the address is computed. Twice for the array of pointers: first the address of the row, then the element.

</details>

<details>
<summary>Why must a function that takes a grid know the number of columns, but not the number of rows?</summary>

The address of `m[i][j]` is $m + (i \cdot C + j) \cdot s$. The columns $C$ occur in it, and the rows do not.

</details>
