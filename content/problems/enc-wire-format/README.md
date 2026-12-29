---
name: enc-wire-format
title: Bytes that nobody can read, and everybody can skip (Protocol Buffers)
tags: [encoding, networking, bits]
difficulty: Intermediate
---

## Statement

`{"user_id": 300, "city": "Lima"}` has 32 characters, and only 7 of them are data. The rest are names and signs that are the same in every message. If two services send each other a million messages a second, it pays to agree on the names beforehand and to send only numbers for them. *Protocol Buffers* do this. The same message has 9 bytes, and an old program can still skip a field that it has never heard of.

A message is a sequence of fields, one after the other. Each field begins with a *key*, the number `field << 3 | kind`, and then comes the value.

| kind | value |
| --- | --- |
| 0 | a number that is not negative, as a varint |
| 1 | 8 bytes |
| 2 | a length as a varint, and then so many bytes |
| 5 | 4 bytes |

A *varint* writes a number in groups of 7 bits, the *lowest* group first. Each group has a byte of its own, and the highest bit of the byte is 1 if another one follows. The keys are varints as well.

Write four functions.

- `varint(n)` returns the bytes for a number $n \ge 0$.
- `zigzag(n)` turns a number that may be negative into one that is not: 0, -1, 1, -2, 2 become 0, 1, 2, 3, 4. `unzigzag(n)` is the way back.
- `encode(fields)` returns the bytes of a message. `fields` is a list of pairs `(field, value)`. A number is written with kind 0, and `bytes` with kind 2.
- `decode(data)` returns such a list. It reads the kinds 0 and 2 and skips fields of the kinds 1 and 5.

### Example

```python
message = encode([(1, 300), (2, b"Lima"), (3, zigzag(-2))])
print(message.hex(" "), len(message))
print(decode(message))
print([len(varint(n)) for n in (1, 127, 128, 2**32, 2**64 - 1)])
print(len(varint(-2 % 2**64)), len(varint(zigzag(-2))))
```

```text output
08 ac 02 12 04 4c 69 6d 61 18 03 11
[(1, 300), (2, b'Lima'), (3, 3)]
[1, 1, 2, 5, 10]
10 1
```

`08` is field 1 with kind 0, and `ac 02` is 300. The last line shows why `zigzag` exists: with the usual form of a negative number, -2 takes ten bytes.

### Rules

- The order of the fields is kept, and a field may appear several times. This is how lists are sent.
- `decode` raises a `ValueError` if the data ends in the middle of a field, if a varint has more than 10 bytes, or if there is another kind than these four.
- `zigzag` works for all numbers from $-2^{63}$ to $2^{63} - 1$.
- Field numbers go from 1 to $2^{29} - 1$.

### Hints

<details>
<summary>Hint 1: seven bits at a time</summary>

`n & 127` is the lowest group, and `n >> 7` what is left. The highest bit of a byte has the value 128. When is a byte the last one?

</details>

<details>
<summary>Hint 2: reading needs a position</summary>

A small function that reads a varint from a position and returns the number and the new position is needed for the key, for numbers and for lengths. Let it also be the one that notices the end of the data.

</details>

<details>
<summary>Hint 3: an end that Python does not notice</summary>

`data[5:100]` gives fewer bytes than you asked for if the data ends before, and no error. Compare the length.

</details>

## Explanation

The names are not in the message. Both sides have a file with the same description, `string city = 2;`, and only the 2 travels. So a field can be given another name at any time, and its *number* must never be used for something else.

What makes the format last is the kind in the key. It does not say what the value means, only *where it ends*. A program from last year that meets field 9 for the first time does not know what it is. It knows how many bytes to skip, and that is enough. Without it, every new field would break all programs that have not been updated yet.

Varints are made for small numbers. They cost one byte up to 127, and ten bytes for the largest ones, two more than a fixed form. For random 64-bit numbers, such as [hashes](python-content-hash-and-cache-path), the fixed kind 1 is better. A negative number has its highest bits set, so it is always at the long end. Zigzag puts the sign into the lowest bit, and the size depends on the distance from 0 again.

Mistakes happen mostly while reading. Data from outside can end anywhere, or contain a length of four billion. A reader that first gets memory for this length can be brought down with a message of five bytes. So compare first, and get the memory afterward.

JSON has its own strengths. One can read it, change it by hand and look at it in every tool. For an interface that strangers use, this is often worth more than the bytes. [Changes to such descriptions](enc-schema-evolution) are a subject of their own.

## Afterwards

<details>
<summary>What is a varint?</summary>

A number in groups of seven bits, the lowest first, with one byte for each. The highest bit of a byte says whether another one follows. Small numbers are short.

</details>

<details>
<summary>How can an old program read a message with a field that it does not know?</summary>

The key of each field has a kind, and with it the program knows how long the value is. It skips it and goes on with the next field.

</details>

<details>
<summary>What is zigzag for?</summary>

In the usual form, a negative number has all its high bits set and becomes ten bytes long as a varint. Zigzag numbers them 0, -1, 1, -2, 2, so that numbers near 0 are short, whatever their sign.

</details>
