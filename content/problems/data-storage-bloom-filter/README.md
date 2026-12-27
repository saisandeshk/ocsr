---
name: data-storage-bloom-filter
title: Certainly not, or perhaps (Bloom filter)
tags: [databases, hashing, probability]
difficulty: Intermediate
---

## Statement

When someone chooses a password, it should not be one that has been leaked before. There are lists of such passwords, with hundreds of millions of entries, too many to keep in the memory of every server. A *Bloom filter* keeps them in about 10 bits each. For that, it is allowed a certain error, in one direction only. "Not in the list" is always right. "In the list" is wrong now and then, and then the user has to choose another password.

The filter is a row of `size` bits that are all 0 in the beginning. Each password has `hashes` places in this row. The function `places` in the starter computes them.

Write a class and a function.

- `BloomFilter(size, hashes)` has two methods. `add(item)` sets the bits at all places of the item to 1. `may_contain(item)` returns `True` if all of them are 1, and `False` otherwise.
- `size_for(items, error)` returns the pair `(size, hashes)` for a filter that wrongly says "perhaps" with the probability `error` after `items` entries:

$$\text{size} = \left\lceil \frac{\text{items} \cdot \ln (1 / \text{error})}{(\ln 2)^2} \right\rceil, \qquad \text{hashes} = \frac{\text{size}}{\text{items}} \cdot \ln 2, \text{ rounded}$$

### Example

1,000 passwords go into 10,000 bits. After that, the filter is asked for 10,000 others. The last line is the size for 100 million passwords and an error of 1 %.

```python
leaked = BloomFilter(10_000, 7)
for n in range(1000):
    leaked.add(f"password{n}")
print(leaked.may_contain("password42"), leaked.may_contain("correct horse"))
wrong = sum(leaked.may_contain(f"other{n}") for n in range(10_000))
print(wrong, "of 10000 are wrong")
print(size_for(100_000_000, 0.01))
```

```text output
True False
96 of 10000 are wrong
(958505838, 7)
```

### Rules

- The bits are in the attribute `bits`, a `bytearray`. Each byte holds eight of them, so it has `size / 8` bytes, rounded up. Which bit of a byte belongs to which place is up to you.
- An item that was added is never denied.
- `may_contain` changes nothing.
- `size` and `hashes` are whole numbers, and `hashes` is at least 1.

### Hints

<details>
<summary>Hint 1: one bit in a row of bytes</summary>

Place 21 is in byte 2, since the bytes 0 and 1 hold the places 0 to 15. In it, it is bit 5. Which two operations give 2 and 5 out of 21 and 8?

</details>

<details>
<summary>Hint 2: set one bit and leave the others</summary>

`1 << 5` is a byte in which only bit 5 is set. `|` sets it in another byte, and `&` asks for it.

</details>

## Theory

### How often is "perhaps" wrong?

Let $m$ be the number of bits, $n$ the number of items, and $k$ the number of hashes. After all items are entered, bits have been set $kn$ times at random places, some of them more than once. A certain bit has been missed every time with the probability

$$z = \left(1 - \frac{1}{m}\right)^{kn} \approx e^{-kn/m}$$

A foreign item gets a wrong "perhaps" if all of its $k$ bits happen to be 1:

$$p = (1 - z)^k$$

### The best number of hashes

More hashes ask more questions, but they also fill the row faster. Where is the best point in between? From $z = e^{-kn/m}$ follows $k = -\frac{m}{n} \ln z$, and with that

$$\ln p = k \ln (1 - z) = -\frac{m}{n} \cdot \ln z \cdot \ln (1 - z)$$

The product $\ln z \cdot \ln (1 - z)$ stays the same if $z$ and $1 - z$ change places, and it is largest in the middle, at $z = 1/2$. So a filter is at its best when half of its bits are set. Then $k = \frac{m}{n} \ln 2$ and $p = 2^{-k}$: each further hash halves the error.

Solved for $m$, this is the formula of the statement. It says that an error of 1 % needs 9.6 bits per item, and each further factor of 10 needs 4.8 more. How long the items are does not matter.

## Explanation

A 0 is a proof: if the item had been added, the bit would be 1. A 1 is only a hint, because another item may have set it. So all errors go in one direction, and it depends on the use whether this is the harmless one. For leaked passwords, it is.

Databases put such a filter in front of each file on the disk. "Is the key in this file?" If the filter says no, the file is not read. If it says perhaps, it is read, and with an error of 1 %, one of 100 files without the key is read for nothing. RocksDB and Cassandra can work like this. PostgreSQL has an index type of this kind as an extension, `bloom`.

Nothing can be deleted. If a bit went back to 0, all other items that use it would be denied. And a filter cannot grow, because the places depend on its size. If there are more items than planned, the error rises, and one builds a new filter from the original list.

`places` does not use Python's `hash`. For texts, that one normally gives other values in every run of the program, so a filter that was saved to a file would be worthless the next day. Two numbers $a$ and $b$ out of one good hash are enough for all places: $a$, $a + b$, $a + 2b$ and so on.

## Afterwards

<details>
<summary>Which answer of a Bloom filter is always right?</summary>

"No". One bit that is still 0 proves that the item was never added.

</details>

<details>
<summary>How many bits per item does an error of 1 % need?</summary>

About 10, however long the items are. For 0.1 %, about 14.

</details>

<details>
<summary>Why can you not take an item out again?</summary>

Its bits may belong to others as well. If they went back to 0, the filter would deny items that are in it.

</details>
