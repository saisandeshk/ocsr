---
name: sys-overflow-check
title: Ask before you add (overflow checks that do not overflow)
tags: [C, integers, undefined behavior]
difficulty: Intermediate
---

## Statement

Will `a + b` still fit into an `int`? The check that comes to mind first is `if (a + b < a)`, for a positive `b`. It is wrong: it overflows itself, and a signed overflow is undefined behavior. The compiler may assume that it never happens, so it takes the condition for false and removes the whole line. A check has to be made *before* the operation, and with numbers that fit.

The numbers here are of a class `Int`, which is in the starter. It computes as C does with an `int` of 32 bits: from `LOW`, which is $-2^{31}$, to `HIGH`, which is $2^{31} - 1$, and `/` cuts off toward zero. Where C would be undefined, it raises an `Undefined`.

Write three functions, in which this never happens.

- `add_fits(a, b)`: whether `a + b` fits.
- `multiply_fits(a, b)`: whether `a * b` fits.
- `read_int(text)` returns the `Int` that a text like `"-120"` stands for, or `None` if this number does not fit. It goes through the digits from the left to the right, and has one `Int` as its memory.

Use only `Int`. Turning it into a Python `int`, which never overflows, would miss the point.

### Example

```python
print(add_fits(HIGH, Int(1)), add_fits(HIGH, Int(-1)))
print(multiply_fits(Int(65536), Int(32768)), multiply_fits(Int(65536), Int(-32768)))
print(read_int("2147483647"), read_int("2147483648"), read_int("-2147483648"))
try:
    print(LOW / Int(-1))
except Undefined as reason:
    print("undefined:", reason)
```

```text output
False True
False True
2147483647 None -2147483648
undefined: 2147483648 does not fit
```

There is one more negative number than there are positive ones. All three functions have to deal with it.

### Rules

- `a` and `b` are any two `Int`. The first two functions return a `bool`.
- The text has an optional `-` and then at least one digit. Leading zeros are allowed, and so is `-0`.
- `read_int` returns an `Int`.
- An `Int` can be added, subtracted, multiplied, divided, negated and compared, also with a small Python number: `a / 10`.
- `Int(ord(c) - ord("0"))` is the value of a digit.

### Hints

<details>
<summary>Hint 1: move one number to the other side</summary>

For a positive `b`, the condition $a + b \le \text{HIGH}$ is the same as $a \le \text{HIGH} - b$. Can the right side overflow? And which of the two limits matters for a negative `b`?

</details>

<details>
<summary>Hint 2: divide the limit</summary>

For two positive numbers, $a \cdot b \le \text{HIGH}$ holds exactly if $b \le \lfloor \text{HIGH} / a \rfloor$. With signs there are four cases. In each of them one asks which limit counts, and in which direction. One division is not allowed: look at the last line of the example.

</details>

<details>
<summary>Hint 3: count downwards</summary>

`2147483648` does not fit, so `-2147483648` cannot be read as a positive number that is negated at the end. Which of the two signs has room for all numbers?

</details>

## Theory

### Why the compiler may remove the check

The C standard says nothing about what happens after a signed overflow. So a compiler can reason: in every run that has a meaning, `a + b` does not overflow. If `b` is positive, then `a + b < a` is false in all of these. A condition that is always false can go, with everything that depends on it.

This makes programs faster: `i + 1 > i` is always true, so a loop with `i <= n` has a known number of rounds. The price is paid by whoever tests for an overflow after it has happened.

## Explanation

All four cases of the product have the same form: one limit is divided by one of the numbers, and the other number is compared with it. The division cuts off toward zero, and this is the right direction each time. The case to watch is $\text{LOW} / (-1)$, which does not fit itself. It is avoided by dividing by the positive number if the signs differ, and by dividing `HIGH` if both are negative.

`read_int` collects the number as a negative one, because every positive `int` has a negative counterpart, and not the other way round. Before each step it asks whether `number * 10 - digit` stays above `LOW`, by solving for `number`.

In practice one uses what the compiler offers. `__builtin_add_overflow(a, b, &sum)` of gcc and clang computes and says whether it fitted, in one instruction and a jump on the overflow flag. C23 has it in `<stdckdint.h>` as `ckd_add`. For reading a number there is `strtol`, which reports a number that is too large through `errno`. `atoi` reports nothing, and is undefined in this case.

With unsigned numbers the check afterwards is right: `a + b < a` says exactly that the sum has wrapped around.

## Afterwards

<details>
<summary>Why may a compiler remove the check if (a + b < a) for a positive int b?</summary>

A signed overflow is undefined, so it may assume that none occurs. Without one, the condition is false for every positive `b`.

</details>

<details>
<summary>How do you ask for two positive int whether their sum fits, without an overflow?</summary>

`a <= INT_MAX - b`. The right side always fits, because `b` is not negative.

</details>

<details>
<summary>For which number is -x undefined in C, and why?</summary>

For $-2^{31}$, the smallest `int`. $2^{31}$ does not fit, because the largest one is $2^{31} - 1$. A division by -1 fails for the same reason.

</details>
