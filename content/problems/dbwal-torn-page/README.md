---
name: dbwal-torn-page
title: Half new, half old (a torn page, and two ways to deal with it)
tags: [databases, storage, recovery]
difficulty: Intermediate
---

## Statement

A database writes a page of 4,096 bytes, and the power fails. The disk does not know what a page is. It writes sectors of 512 bytes, in any order that suits it, and some of the eight are on the disk now and some are not. The page is *torn*: neither the old one nor the new one. No log of the form "in this page, set row 7 to 30" can mend it, because the rest of the page is damaged as well.

The page first needs something by which one can see that it is torn, and then a second copy from which it can be mended. MySQL's InnoDB writes each page twice for that: first into a place of its own, the *journal*, and then where it belongs. At any moment at most one of the two is torn.

A `Disk` is given. `disk.pages` is a list of pages, `disk.journal` is one more page, and `disk.write(place, page)` writes a page to the place with this number, or into the journal if `place` is `None`. It writes sector by sector, in a random order, and raises `Crash` when the power fails.

A page consists of 4 bytes of checksum, 4 bytes with its own number, and 4,088 bytes of content. Numbers have the largest byte first. The checksum is `zlib.crc32` of all that follows it.

Write four functions.

- `seal(number, content)` returns the 4,096 bytes of the page.
- `is_whole(page)`: whether the checksum is right.
- `save(disk, number, content)` writes the page into the journal first, and then to its place.
- `repair(disk)` is called once after a crash, before anything else. Afterwards every page is whole again, and is either what it was before the last `save` or what that wanted to write.

### Example

Page 1 is written over, and the power fails after 0, 1, 2 … sectors. What does one find after the restart?

```python
old, new = b"o" * 4088, b"n" * 4088

def after_a_crash(sectors, safe):
    disk = Disk([seal(0, old), seal(1, old)])
    disk.power = sectors
    try:
        save(disk, 1, new) if safe else disk.write(1, seal(1, new))
    except Crash:
        disk.power = None
    if safe:
        repair(disk)
    page = disk.pages[1]
    return chr(page[8]) if is_whole(page) else "torn"

print(*[after_a_crash(n, safe=False) for n in range(9)])
print(*[after_a_crash(n, safe=True) for n in range(17)])
```

```text output
o torn torn torn torn torn torn torn n
o o o o o o o o o n n n n n n n n
```

Without the journal, seven of nine crashes destroy the page. With it, there is an old page or a new one after each of them.

### Rules

- `content` always has 4,088 bytes. Nothing else than `disk.write` may change the disk, also in `repair`.
- `save` writes two pages, and no more. The journal is not cleaned up afterwards.
- `repair` writes at most one page: nothing at all if no page was torn. A new disk has a journal of zeros, which is not whole.
- When `repair` runs, at most one page of `disk.pages` is torn, and only if a `save` was interrupted. The power may also fail during `repair`. It is then called again.
- The journal can hold the page of a `save` that ended well long ago. The page in its place is then whole, and stays as it is.

### Hints

<details>
<summary>Hint 1: which of the two can be torn?</summary>

If the crash came while the journal was written, what is the state of the page in its place? And if it came later, what is the state of the journal?

</details>

<details>
<summary>Hint 2: where the copy belongs</summary>

After the crash, nobody remembers which page was being written. But the page in the journal says it itself: its number is in the bytes 4 to 7.

</details>

## Theory

### Three cases

| the crash comes | journal | the page in its place | repair |
| --- | --- | --- | --- |
| while the journal is written | torn | old and whole | nothing to do |
| while the page is written | new and whole | torn | copy the journal |
| before or after | whole | whole | nothing to do |

The case in which both are torn does not exist, because the second write begins only when the first one has ended. For this, the program has to wait until the disk says that the journal is really there (`fsync`). Without waiting, the disk may mix the 16 sectors, and the table is worth nothing.

### How good is the checksum?

If a page is torn, its bytes are a mixture that nobody has planned. It passes the test with a chance of about 1 in $2^{32}$. For errors in a single run of at most 32 bits, a CRC does not leave it to chance: it finds each one.

## Explanation

Twice the writing sounds like half the speed. In InnoDB the journal takes many pages in one go, one behind the other, and a single wait is enough for all of them. So it costs much less than double.

PostgreSQL goes another way. When a page is changed for the first time after a checkpoint, the *whole page* is put into the log and not only the change. After a crash, that copy replaces whatever is on the disk, torn or not, and the later changes are applied to it. The log then becomes several times as long right after each checkpoint. SQLite, unless one asks for something else, keeps the *old* page in a journal and goes back to it.

A frequent mistake is to copy the journal back in every case. That seems harmless, but the journal may be the remains of a save from long ago. In a store that has other ways to write, one would bring back an old page. The rule here is: only a page that is torn is touched.

The checksum alone is useful too. Disks lose bits over the years without a word. With a checksum, a database says "this page is damaged" and does not give a wrong answer. PostgreSQL has these checksums as a choice when a database is made, and since version 18 they are on if one does not say otherwise.

## Afterwards

<details>
<summary>What is a torn page, and why can the usual log not mend it?</summary>

A page of which only some sectors were written when the power failed. The log describes changes to single rows, and has to start from a page that is whole. The rest of a torn page is damaged as well.

</details>

<details>
<summary>How does writing a page twice protect it?</summary>

The copy is written first and is complete on the disk before the page itself is touched. So at least one of the two is whole at any moment, and the checksum says which one.

</details>

<details>
<summary>What does PostgreSQL do in place of a second write?</summary>

At the first change of a page after a checkpoint it puts the whole page into its log. After a crash it starts from this copy and never needs what is on the disk.

</details>
