---
name: sys-usual-conversions
title: Is -1 smaller than 1? In C it depends (usual arithmetic conversions)
tags: [C, types, integers]
difficulty: Intermediate
---

## Statement

`if (i < strlen(s))` is never true for `i = -1`. The left side is an `int`, the right side is unsigned, and before C compares the two it brings them to one type. As an unsigned number, -1 is the largest one that there is.

There are eight types here: `char` (8 bits), `short` (16), `int` (32), `long` (64), and each of them with `unsigned` in front. As with gcc on x86-64, a `char` is signed. A signed type with $w$ bits holds the numbers from $-2^{w-1}$ to $2^{w-1} - 1$, an unsigned one those from 0 to $2^w - 1$.

Before an operation, C does this with the two types:

1. Each type that is narrower than `int` becomes `int`, also an unsigned one. This is the *promotion*.
2. If the types are the same now, they stay. Otherwise the wider one wins. If both have the same width, the unsigned one wins.

Write three functions. A type is a string, like `"unsigned short"`.

- `convert(value, kind)` returns what a whole number becomes when it is stored in this type: the one number that the type can hold and that differs from the value by a multiple of $2^w$.
- `common(a, b)` returns the type in which C computes with operands of the types `a` and `b`.
- `apply(sign, left, right)` computes `left sign right`. Both are pairs `(value, type)`, and so is the result. `sign` is one of `+ - * / < > ==`.

### Example

```python
print(apply("<", (-1, "int"), (1, "unsigned int")))
print(apply("<", (-1, "long"), (1, "unsigned int")))
print(apply("+", (255, "unsigned char"), (1, "unsigned char")))
print(apply("-", (3, "unsigned int"), (5, "int")))
```

```text output
(0, 'int')
(1, 'int')
(256, 'int')
(4294967294, 'unsigned int')
```

The second line is right again, because a `long` has room for every `unsigned int`.

### Rules

- Both values are converted to the common type first, and the result has this type too. Only comparisons give an `int`, 1 or 0.
- An unsigned result that does not fit is converted, so it wraps around. A signed one that does not fit is *undefined* in C, and here an `OverflowError`.
- `/` cuts off toward zero, and a division by 0 raises a `ZeroDivisionError`.
- The value in a pair always fits its type.
- `WIDTH` is in the starter, and gives the bits of the four signed types.

### Hints

<details>
<summary>Hint 1: which numbers can the type hold?</summary>

First take the value modulo $2^w$. For an unsigned type that is the answer. For a signed one, some of the results lie too high. By how much?

</details>

<details>
<summary>Hint 2: compare the pair of width and sign</summary>

After the promotion, the winner is the one with the larger pair (width, unsigned or not). Python compares such pairs from the left.

</details>

<details>
<summary>Hint 3: how do you notice an overflow?</summary>

Compute the result with Python's exact numbers, and convert it. What does it mean if that changed it, for an unsigned type, and what for a signed one?

</details>

## Theory

### Where these rules come from

A processor has no instruction that adds an `int` to an `unsigned int`. It adds two patterns of 32 bits, and compares two of them either as signed or as unsigned numbers. So the compiler has to choose one type for both sides.

The promotion has the same reason: arithmetic in 8 or 16 bits was slow or did not exist on many machines, so everything small is computed as `int`. That is why `255 + 1` in two `unsigned char` is 256. It becomes 0 only when it is stored in an `unsigned char` again.

At equal width the unsigned type wins, because the conversion to it always has a defined result. A negative number is turned into a large one without a word.

## Explanation

The mistakes behind these rules are of three kinds:

- *A comparison with a size.* `sizeof`, `strlen` and `size_t` are unsigned long. `n - 1 >= 0` is true for each unsigned `n`, also for 0, so a loop that counts down never ends.
- *A difference.* `3u - 5` is 4294967294. Whoever wants to know whether `a` is at least `b` should ask `a >= b`, and not look at the sign of `a - b`.
- *A product of small types.* Two `unsigned short` of 65535 are promoted to `int`, and their product, 4294836225, does not fit. It looks like unsigned arithmetic, and it is a signed overflow, so the compiler may assume that it never happens.

`gcc -Wall` is silent about most of this in C. `-Wextra` or `-Wsign-compare` warns about the comparisons, and `-fsanitize=undefined` finds the overflow at run time.

Python has a single type of whole number without a limit. Rust goes the other way: it refuses `i32 < u32`, and one has to write the conversion.

## Afterwards

<details>
<summary>Why is -1 < 1u false in C?</summary>

Both are 32 bits wide, so the unsigned type wins. -1 becomes 4294967295, which is not smaller than 1.

</details>

<details>
<summary>What is the type of a + b for two unsigned char, and why?</summary>

`int`. Every type that is narrower than `int` is promoted to `int` before the arithmetic, and all values of an `unsigned char` fit there.

</details>

<details>
<summary>What happens at an overflow of an unsigned type, and what at one of a signed type?</summary>

An unsigned result wraps around modulo $2^w$, and that is guaranteed. A signed overflow is undefined behavior: the compiler may assume that it does not occur.

</details>
