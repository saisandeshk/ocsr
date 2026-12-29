---
name: ts-gorilla
title: Two readings that are nearly the same (Gorilla, compression with XOR)
tags: [databases, compression, time-series]
difficulty: Advanced
---

## Statement

A thousand machines report their temperature, their load and a hundred other numbers every few seconds. Each number is a float with 64 bits. Most of the time it is the same as the one before, or a little different. A database for such series can store most values in a single bit, without losing anything. The method was published in 2015 for a system at Facebook called Gorilla, and most databases for time series use it or something close to it.

The idea: put the bits of two neighbors on top of each other and note where they differ. This is what the operation XOR does, `^` in Python. If the numbers are equal, all bits of the result are 0. If they are close, there are zeros at the front and often at the back as well, and only the part in the middle has to be written down.

Write two functions.

- `pack(values)` returns the code of a list of floats as a string of `"0"` and `"1"`.
- `unpack(bits, count)` returns the list of the `count` floats.

The first value is written with all its 64 bits. For each following one, let $x$ be the XOR of its bits with those of the value before:

- $x = 0$: write `0`.
- Otherwise count the zeros at the front of $x$, but at most 31, and those at the back. What lies between them is the *window*.
    - If there is a window from before, and all ones of $x$ lie inside it, write `10` and then the bits of $x$ in this *old* window. The old window stays.
    - Otherwise write `11`, the number of zeros at the front with 5 bits, the length of the window minus 1 with 6 bits, and the bits in the window. This is the new window.

`as_int(value)` and `as_float(number)` are given. They turn a float into the integer with the same 64 bits, and back.

### Example

The same thermometer in four ways: always the same number, in steps of a half, in tenths, and in tenths but written as whole numbers.

```python
steps = [i // 10 % 3 for i in range(1000)]
series = {
    "steady": [21.5] * 1000,
    "halves": [21.5 + s / 2 for s in steps],
    "tenths": [round(21.5 + s / 10, 1) for s in steps],
    "whole": [215.0 + s for s in steps],
}
for name, values in series.items():
    bits = pack(values)
    print(f"{name:7} {len(bits) / 1000:6.2f}", unpack(bits, 1000) == values)
print(pack([2.0, 3.0])[64:])
```

```text output
steady    1.06 True
halves    1.47 True
tenths    5.74 True
whole     1.57 True
11011000000001
```

The numbers are bits per value, and 64 of them would be needed without the code. Tenths take more than three times as many as whole numbers with the same steps.

### Rules

- `unpack(pack(values), len(values))` gives back every value with exactly the same bits. This includes `-0.0`, infinity, and `nan`.
- Without values, the code is an empty string.
- A window has at least one bit and at most 64. With more than 31 zeros at the front, the window begins after 31.
- A value that is equal to the one before does not change the window.

### Hints

<details>
<summary>Hint 1: zeros at both ends</summary>

`x.bit_length()` says how many bits are left if those zeros at the front are dropped. At the back, write the number as a string of 64 digits and see what `rstrip` leaves of it. If you hold everything as strings with 64 digits, a window is a slice.

</details>

<details>
<summary>Hint 2: does it fit into the old window?</summary>

It fits if there are at least as many zeros at the front as the window leaves out there, and the same at the back. For the front, does it matter whether you take the count before or after the limit of 31?

</details>

<details>
<summary>Hint 3: reading back</summary>

Keep a position in the string, and a small helper that returns the next $n$ bits and moves on. The reader needs the same three things as the writer: the last value, and the two ends of the window.

</details>

## Explanation

Why do tenths cost so much? 0.1 has no end in binary, as 1/3 has none in decimal. So 21.6 fills all 52 bits behind the point with a pattern, and so does 21.7, and the two patterns have little in common. In whole numbers and halves, nearly all these bits are 0. The value of the measurement is the same and the cost is not. If you know that a sensor has one digit behind the point, it pays to store the number times ten. Newer methods such as ALP find this out by themselves.

The old window is used again for a good reason. A new one costs 13 bits before the first useful bit, and neighbors tend to differ in the same places. But it can also be a bad choice: once the window has become wide, it stays wide, though later differences would fit in a narrow one. The rule of the paper does not look at this.

The times are compressed in another way. A reading comes every 60 seconds, so the difference between two times is nearly always 60. The *difference of the differences* is nearly always 0, and a 0 costs one bit. In the paper, 96 percent of the times took one bit, and a point of 16 bytes took 1.37 bytes on average.

There is a price. To read the thousandth value, one has to go through all those before it. So such series are cut into blocks, of two hours in Gorilla, and each block begins anew.

## Afterwards

<details>
<summary>Why is XOR with the value before a good way to store measurements?</summary>

Neighbors are often equal, which gives 0 and costs one bit. If they are close, sign, exponent and the first bits agree, so that there are zeros at the front, and only a part of the 64 bits has to be stored.

</details>

<details>
<summary>Why does a series in tenths of a degree compress worse than one in whole numbers?</summary>

Tenths have no finite binary form. The rounded pattern fills the whole number, and the patterns of two neighbors differ nearly everywhere. Whole numbers end in a row of zeros.

</details>

<details>
<summary>How are the times of a series compressed?</summary>

One stores by how much the distance between two times differs from the distance before. With regular measurements this is nearly always 0, for which one bit is enough.

</details>
