---
name: bin-hexdump
title: What is in these bytes? (hexdump and byte order)
tags: [security, binary, memory]
difficulty: Beginner
---

## Statement

A program, a picture, a piece of memory: from below, everything is a row of bytes. They do not say what they mean. The same four bytes are a number, a word or an instruction, depending on who reads them. To look at them without deciding, one uses a *hexdump*. To read them as something, one has to know where it begins, how long it is, and in which order the bytes stand. And one has to stop at the end of the data.

- `hexdump(data, start=0)` returns the bytes as text, 16 in a line. `start` is the address of the first one.
- `number(data, at, size, signed=False)` reads a whole number of `size` bytes that begins at the index `at`. The *least* significant byte comes first (*little-endian*), as on nearly all computers of today:

$$n = \sum_{i=0}^{\text{size}-1} \text{data}[\text{at} + i] \cdot 256^i$$

  With `signed`, it is a number in two's complement: if the highest bit is set, subtract $256^{\text{size}}$.
- `text(data, at)` reads a text as C stores it: from `at` up to the first byte 0, which is not a part of it. It returns the `bytes` before the 0.

A line of the dump consists of the address as 8 hexadecimal digits, two spaces, the bytes as two digits each with a space between them and one more space after the eighth, two spaces, and then the same bytes as letters between two `|`. The codes from 32 to 126 are shown as their letter, all others as a dot.

### Example

Two numbers of 4 bytes, a text, and the beginning of a picture file, all in one row of bytes.

```python
data = b"\xfe\xff\xff\xff\x10\x27\x00\x00config.txt\x00\x89PNG"
print(hexdump(data, start=0x4010))
print(number(data, 0, 4), number(data, 0, 4, signed=True), number(data, 4, 4))
print(text(data, 8), text(data, 15))
```

```text output
00004010  fe ff ff ff 10 27 00 00  63 6f 6e 66 69 67 2e 74  |.....'..config.t|
00004020  78 74 00 89 50 4e 47                              |xt..PNG|
4294967294 -2 10000
b'config.txt' b'txt'
```

The number 10,000 is `2710` in hexadecimal, and stands in memory as `10 27`.

### Rules

- Hexadecimal digits are small letters. If the last line has fewer than 16 bytes, spaces fill the gap, so that the first `|` stands below those of the other lines.
- Lines are separated by `\n`, with none at the end. For no data, the result of `hexdump` is `""`.
- If a number does not lie completely inside of `data`, `number` raises a `ValueError`. The same is true for a negative `at` and for a `size` below 1.
- `text` raises a `ValueError` if `at` is no index of `data` (from 0 to its length minus 1), or if there is no 0 from `at` to the end.
- `data` is `bytes`.

### Hints

<details>
<summary>Hint 1: one line first</summary>

Write a line for 16 bytes, and then for 3. `f"{b:02x}"` gives two digits, and `f"{left:<48}"` fills a text with spaces up to 48 characters. How wide are 16 bytes with all their spaces?

</details>

<details>
<summary>Hint 2: what Python does at the edge</summary>

`data[-2:2]` and `data[100:104]` raise nothing. They return fewer bytes, or none. So who has to compare `at + size` with the length?

</details>

<details>
<summary>Hint 3: the end of a text</summary>

`data.find(0, at)` gives the index of the next 0. What does it give if there is none, and what would a slice up to this number be?

</details>

## Theory

### Which byte comes first

The number 10,000 is $39 \cdot 256 + 16$, in hexadecimal `27 10`. A machine that puts the byte with the 16 at the lowest address is called little-endian. This looks backward in a dump, since we write the largest digit first. It has one advantage: the byte at place $i$ always counts $256^i$, however long the number is. So the first byte of a number with 8 bytes is also that number with 1 byte, if it is small enough.

In network packets, and in many files such as PNG pictures, the largest byte comes first. Whoever reads a file has to know from its description which one it is.

### Negative numbers

With 4 bytes there are $2^{32}$ patterns. Two's complement gives the upper half of them to the negative numbers: the pattern of $n$ and that of $n - 2^{32}$ are the same. Addition then needs no special case, because $-2 + 5$ and $(2^{32} - 2) + 5$ differ by $2^{32}$, which does not fit into 4 bytes anyway.

## Explanation

The checks are more than half of the work, and this is how it should be. In C, `text` is one line without them, and it reads on behind the data if there is no 0. What it then returns is whatever lies there. The mistake called Heartbleed, in 2014, was of this kind: a program believed a length that a stranger had sent, and sent back up to 64 kilobytes of its memory, with passwords and keys.

In Python, nothing is read from behind the end. But the slice gets shorter without a word, and a number made of 2 bytes in place of 4 looks as good as any other. `at = -4` reads the last four bytes. An error at the place where it happens is worth more than a strange result far from there.

The library does the same: `int.from_bytes(data[at:at + size], "little", signed=signed)` and `struct.unpack_from("<I", data, at)`. The second one checks the end for you, and the first does not.

`hexdump -C` prints dumps in this form. If lines repeat, it shows a single `*` for them.

With these three functions one can take [a program file](bin-elf-protections) apart.

## Afterwards

<details>
<summary>The bytes 01 00 00 00 stand in memory. Which number is it, on a usual computer?</summary>

The number 1. The least significant byte comes first. Read in the other order, it would be 16,777,216.

</details>

<details>
<summary>How does C know where a text ends, and what happens if that is missing?</summary>

At the first byte 0. Without it, the program reads on into whatever lies behind.

</details>

<details>
<summary>What does a reader of binary data have to check before it reads a number?</summary>

That all its bytes lie inside the data. The beginning alone is not enough.

</details>
