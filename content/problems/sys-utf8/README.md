---
name: sys-utf8
title: One letter, one to four bytes (UTF-8 by hand)
tags: [bytes, text, C]
difficulty: Intermediate
---

## Statement

Every letter has a number, its *code point*: `A` is 65, `é` is 233, `€` is 8364, and the numbers go up to 1,114,111. A file has only bytes, and a byte ends at 255. UTF-8 is the agreement on how to write such a number with one to four bytes. Almost every page of the web is written in it.

The first byte says how long the letter is. Every other byte begins with the bits `10`. The places marked `x` hold the bits of the number, the highest ones first:

| numbers | bytes |
| --- | --- |
| 0 to 127 | `0xxxxxxx` |
| 128 to 2,047 | `110xxxxx 10xxxxxx` |
| 2,048 to 65,535 | `1110xxxx 10xxxxxx 10xxxxxx` |
| 65,536 to 1,114,111 | `11110xxx 10xxxxxx 10xxxxxx 10xxxxxx` |

Write two functions, without `encode`, `decode` and `chr`.

- `to_bytes(code)` returns the bytes of one code point.
- `to_codes(data)` returns the list of the code points that these bytes hold. If the bytes are not UTF-8, it raises a `ValueError`.

### Example

`é` fits into 11 bits. Written with 5 and 6 of them, 233 is `00011 101001`.

```python
for code in (65, 233, 8364):
    print(code, "is", to_bytes(code).hex(" "))
print(to_codes(bytes([0x63, 0x61, 0x66, 0xC3, 0xA9])))
for wrong in (bytes([0xC3]), bytes([0xA9]), bytes([0xC0, 0xAF])):
    try:
        print(to_codes(wrong))
    except ValueError:
        print(wrong.hex(" "), "is not UTF-8")
```

```text output
65 is 41
233 is c3 a9
8364 is e2 82 ac
[99, 97, 102, 233]
c3 is not UTF-8
a9 is not UTF-8
c0 af is not UTF-8
```

The last one would be a slash written with two bytes. Its number, 47, fits into one byte, so this way of writing it is forbidden.

### Rules

- Every number has exactly one right way to be written: the shortest one. Bytes that write a number longer than needed are not UTF-8.
- The numbers from `0xD800` to `0xDFFF` are no letters, and neither is anything above `0x10FFFF`. For these, and for a negative number, `to_bytes` raises a `ValueError`. Bytes that would give such a number are not UTF-8.
- Not UTF-8 either: a byte `10xxxxxx` where a letter should begin, a first byte that is in no line of the table, and a letter that ends too early.
- No bytes give an empty list.

### Hints

<details>
<summary>Hint 1: which bits go where?</summary>

`code & 0x3F` gives the last six bits, and `code >> 6` is what is left for the bytes before. How do you put the bits `10` in front of six others?

</details>

<details>
<summary>Hint 2: the length first</summary>

Look at the first byte alone. How many bytes does the letter have, which bits of it belong to the number, and what is the smallest number that needs this length? Three values for each line of the table, and the rest is the same for all.

</details>

<details>
<summary>Hint 3: two directions, one rule</summary>

Once you have a number, how can `to_bytes` help you to see whether it was written in the only right way?

</details>

## Theory

### Why it is made like this

- *Old files stay right.* A text with only English letters has the same bytes in ASCII and in UTF-8.
- *One can begin anywhere.* A byte that begins with `10` is never the start of a letter. After a jump into the middle of a file, one goes back at most three bytes to find a start.
- *Searching works on bytes.* The bytes of one letter never occur inside another one. So `strstr` finds `é` in UTF-8 without knowing about it.
- *Sorting by bytes sorts by number.* A longer letter has a larger first byte.

The price is that the letter number $n$ is not at byte number $n$. `strlen("café")` is 5.

## Explanation

The second function checks its result with the first one. That covers three rules at once: too long, not a letter, too large. It is slower than comparing with the smallest number of each length, and there is less to get wrong.

The rule about the shortest way looks like pedantry, and it closes a hole. A web server forbids `../` in a path, and compares bytes. If a later step reads `c0 af` as a slash, `..` followed by these two bytes passes the check and leaves the folder. This attack worked on real servers around the year 2000.

The numbers from `0xD800` to `0xDFFF` are reserved for UTF-16, which writes large numbers as a pair of them. JavaScript, Java and Windows use UTF-16 inside, so the emoji `😀` has length 2 there. In UTF-8 it has four bytes, and in Python's `len` it counts as 1.

Python's `bytes.decode` applies the same rules as you did. With `errors="replace"` it puts the sign `U+FFFD` in the place of what it cannot read, and goes on.

## Afterwards

<details>
<summary>How do you see from a single byte of UTF-8 whether a letter begins there?</summary>

A byte that begins with the bits `10` is the continuation of a letter. Every other one is the start of one, and the number of leading ones says how many bytes the letter has.

</details>

<details>
<summary>What does strlen return for the text "café" in UTF-8, and why?</summary>

It returns 5. It counts bytes up to the 0, and `é` has two of them.

</details>

<details>
<summary>Why must a program refuse a letter that is written with more bytes than it needs?</summary>

Otherwise one letter has several spellings. A check that compares bytes misses the others, and a later step still reads the forbidden letter.

</details>
