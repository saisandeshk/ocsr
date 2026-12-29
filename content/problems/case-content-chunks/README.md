---
name: case-content-chunks
title: One letter at the front, and the rest need not be sent (content-defined chunks)
tags: [storage, hashing, system-design]
difficulty: Intermediate
---

## Statement

A program keeps a folder equal on several computers. If one page changes in a file of a gigabyte, it does not want to send the gigabyte. So it cuts files into pieces, gives each one its hash as a name, and sends only the pieces that the server does not have.

If one cuts every 1,000 bytes, this fails as soon as somebody inserts a single letter at the beginning. Everything moves by one place, each piece has a different content, and all are new. The remedy is to let the *content* decide where to cut. One looks for places where the last few bytes have a certain rare property. If such a place moves, the cut moves with it.

The property comes from a number $h$ that is updated with each byte $b$, where `GEAR` is a given table of 256 random numbers with 64 bits:

$$
h \leftarrow (2 h + \text{GEAR}[b]) \bmod 2^{64}
$$

Each older byte moves up by one bit with each step, and after 64 steps it has dropped out. So $h$ depends only on the last 64 bytes.

Write three functions.

- `cut(data, bits, smallest, largest)` cuts the data into a list of pieces. For each piece, `h` begins at 0. A piece ends *after* a byte if the upper `bits` bits of `h` are all 0 and the piece has at least `smallest` bytes, or if it has `largest` bytes. The rest at the end is a piece too.
- `upload(store, data, way)` puts a file into the store. `store` is a dictionary from the name of a piece to its content, and `way` is a function that turns data into pieces. Return the pair of the list of the names and the number of bytes that were really new.
- `download(store, names)` returns the file.

`name_of(piece)` is given.

### Example

```python
rng = np.random.default_rng(0)
old = rng.bytes(200_000)
new = b"!" + old[:150_000] + b"some more words" + old[150_000:]

def by_length(data):
    return [data[i : i + 2000] for i in range(0, len(data), 2000)]

def by_content(data):
    return cut(data, bits=11, smallest=200, largest=8000)

for way in (by_length, by_content):
    store = {}
    names, first = upload(store, old, way)
    names, second = upload(store, new, way)
    print(way.__name__, len(names), first, second, download(store, names) == new)
```

```text output
by_length 101 200000 200016 True
by_content 71 200000 8835 True
```

The two insertions have changed 16 bytes. With fixed lengths, the whole file is new, with cuts by content, only the pieces around the two places.

### Rules

- `1 <= smallest <= largest`, and `bits` is between 1 and 64. In the tests, `smallest` is sometimes less than 64.
- The pieces put together are the data. Empty data has no pieces.
- `h` is updated for each byte of a piece, also for the first `smallest - 1` ones.
- A piece that appears twice in the same file counts as new only once.
- `download` raises a `KeyError` if a piece is missing.
- 300,000 bytes are cut in a fraction of a second.

### Hints

<details>
<summary>Hint 1: the upper bits</summary>

The upper `bits` bits of a number with 64 bits are 0 exactly if the number is smaller than a certain power of two.

</details>

<details>
<summary>Hint 2: 64 bits in Python</summary>

Numbers in Python have no limit. So cut off what goes beyond 64 bits after each step, with `& (2**64 - 1)`.

</details>

## Theory

### How long is a piece, and when are the cuts back in step?

With random data, the condition is true for each byte with the probability $2^{-\text{bits}}$. So after the smallest length, one waits for $2^{\text{bits}}$ bytes on average, and a piece has about $\text{smallest} + 2^{\text{bits}}$ bytes. In the example, this is $200 + 2048$, a little less because of the upper limit.

After an insertion, the old and the new file have cuts at different places at first. As soon as both have a cut at the *same* place of the old content, everything after it is equal, because each piece starts anew. Without a smallest length, this would be the very next place with the property that lies more than 64 bytes behind the insertion. With a smallest length, such a place may be skipped in one of the files, since its piece is still too short. Then it takes one or two pieces more.

## Explanation

Why the upper bits and not the lower ones? In the lowest bit of $h$, there is only the last byte, since all others have been moved up. In the highest one, there are all 64. If one looked at the lower 11 bits, only the last 11 bytes would decide. This works too, but in texts with many repetitions, there are then many cuts at the same words, or none.

The two limits protect against extreme data. A file with nothing but zeros would have either a cut after each byte or none at all.

The size of a piece is a compromise. Small pieces find more in common, but each one needs a name, an entry in a database and a request. Backup programs use pieces between some kilobytes and a few megabytes.

There is a trap in the shortcut "I have the hash, so I need not send the piece". If the server accepts a file on the word of its hashes alone, then somebody who knows only the hash of a foreign file can put it into their own folder and download it. So one shares pieces only within one account, or asks for a proof that somebody really has the content.

Deleting is the second difficult point. A piece may belong to many files. One counts how many need it, or goes through all lists from time to time and removes what appears in none, and one must not remove what somebody is [uploading at this very moment](lake-table-commits).

## Afterwards

<details>
<summary>Why does cutting a file into pieces of equal length not help after an insertion at the beginning?</summary>

All following bytes move, so each piece has a different content and a different hash.

</details>

<details>
<summary>How do cuts by content work?</summary>

One computes a number from the last few bytes at each place, and cuts where it has a certain rare property. If the content moves, the cuts move with it.

</details>

<details>
<summary>What does the number of bits decide, and what is the drawback of small pieces?</summary>

It decides the average length, about two to the power of the bits. Small pieces find more in common, but need more names, more entries and more requests.

</details>
