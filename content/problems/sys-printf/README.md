---
name: sys-printf
title: The letter decides what the bits mean (printf by hand)
tags: [C, bits, text]
difficulty: Intermediate
---

## Statement

`printf("%d %u %x", n, n, n)` prints three different things for one and the same `n`. The function gets 32 bits and no word about their type. All it knows is the letter behind the `%`. This is why a wrong letter gives a wrong number, and no error.

A conversion begins with `%` and ends with its letter. Between the two may stand, in this order: flags, a width, a precision, and an `l`.

| letter | what it takes | what it prints |
| --- | --- | --- |
| `d` | the lowest 32 bits, as a signed number | decimal, with `-` if it is negative |
| `u` | the lowest 32 bits, as an unsigned number | decimal |
| `x` | the lowest 32 bits, as an unsigned number | hexadecimal, with small letters |
| `c` | the lowest 8 bits | the character with this number |
| `s` | a text | the text |

- With an `l` in front of `d`, `u` or `x`, it is the lowest 64 bits.
- The *width* is the smallest number of characters. What is shorter gets blanks on the left.
- The flag `-` puts the blanks on the right. The flag `0` fills with zeros instead, between the sign and the digits. The flag `+` puts a `+` in front of a signed number that is not negative.
- A *precision* is a dot and a number. Here only `s` has one: it is the largest number of characters that are taken from the text.
- `%%` prints a percent sign, and takes no argument.

Write two functions, without Python's own formatting of numbers with `%` or `format`.

- `digits(value, base)` returns the digits of a whole number that is not negative, as a text, for a base from 2 to 16.
- `format_c(layout, *args)` returns what `printf` would print.

### Example

```python
print(format_c("%d %u %x", -1, -1, -1))
print(format_c("%d %ld", 3_000_000_000, 3_000_000_000))
print(format_c("|%6d|%-6d|%06d|%+d|", -42, -42, -42, 42))
print(format_c("%c is %d, and %.3s has 100%%", 65, 65, "abcdef"))
```

```text output
-1 4294967295 ffffffff
-1294967296 3000000000
|   -42|-42   |-00042|+42|
A is 65, and abc has 100%
```

3 billion does not fit into the 32 bits of `%d`, and what is left of it is a negative number.

### Rules

- An argument for a number is a Python `int` of any size, which stands for its bits. `-1` is a row of ones that never ends, so `value & 0xFFFFFFFF` gives its lowest 32 bits.
- Several flags may stand together, in any order. If both `-` and `0` are there, `0` does nothing.
- `0` is used only with `d`, `u` and `x`, and `+` only with `d`.
- `%c` and `%s` keep to the width too.
- There are as many arguments as conversions, and no layout has another letter than these.
- The number 0 has one digit.

### Hints

<details>
<summary>Hint 1: from unsigned to signed</summary>

Of 32 bits, the highest one counts $-2^{31}$ and not $2^{31}$. By how much is the unsigned number too large if this bit is 1?

</details>

<details>
<summary>Hint 2: find the conversions</summary>

One regular expression can take a whole conversion apart: flags, width, precision, `l` and letter, each in a group of its own. `re.sub` accepts a function that says what goes into the place of each match.

</details>

<details>
<summary>Hint 3: where do the zeros go?</summary>

Keep the sign apart from the digits until the end. Zeros go between the two, and blanks go in front of both or behind both.

</details>

## Explanation

The solution has three separate steps: cut out the bits, choose sign and digits, fill up to the width. Most mistakes come from mixing them. Whoever fills with zeros first and puts the sign in front afterwards gets `-000042`, one character too wide.

In C the arguments have no types when they arrive. `printf` is declared with `...`, and reads from registers and from the stack whatever the layout tells it to read. Too few arguments give numbers that somebody else left there. With a layout that comes from outside, as in `printf(input)`, a stranger can read the stack in this way, and with the letter `n` even write to memory. That is why one writes `printf("%s", input)`.

The compiler reads the layout as well, if it is written in the call. `gcc -Wall` compares each letter with the type of its argument and warns. A layout that is put together while the program runs is checked by nobody.

A `%d` for a `long` is a mistake that stays hidden for years: as long as the numbers are small, the lowest 32 bits are the whole number.

The real function has more: `%f` and its relatives, for which one needs exact arithmetic with large numbers, a precision for whole numbers too, and `*` for a width that is an argument.

## Afterwards

<details>
<summary>What does printf("%u", -1) print, and why?</summary>

It prints 4294967295. The bits of -1 are 32 ones, and read as an unsigned number they are $2^{32} - 1$.

</details>

<details>
<summary>Why does printf not notice that an argument has the wrong type?</summary>

No types arrive, only bits. The function believes the letters in the layout. Only the compiler can compare the two, and it warns if the layout is written in the call.

</details>
