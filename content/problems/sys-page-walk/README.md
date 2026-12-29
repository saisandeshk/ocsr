---
name: sys-page-walk
title: Four reads before the one you wanted (page table walk and TLB)
tags: [virtual memory, paging, caches]
difficulty: Advanced
---

## Statement

Each address in your program is a fiction. Before the processor can read a number from memory, it has to find out where in the real memory it lies, and the answer stands in memory too, in tables that the kernel has written. On x86-64 that takes up to four more reads. A small cache, the *TLB*, spares almost all of them, as long as the program stays on few pages.

An address has 48 bits. The lowest 12 are the *offset* in a page of 4,096 bytes. The other 36 are four numbers of 9 bits each, the highest first, and each is an index into one table:

| bits | 47 to 39 | 38 to 30 | 29 to 21 | 20 to 12 | 11 to 0 |
| --- | --- | --- | --- | --- | --- |
| used for | first table | second | third | fourth | offset |

A table has 512 entries of 8 bytes. `memory` is a dictionary from the address of an entry to its value, and an entry that is missing is 0. In an entry:

- bit 0: there is something behind this entry. If it is 0, the walk ends with a `PageFault`.
- bit 1: writing is allowed.
- bit 7: *large page*. Only in the second and the third table: the entry names no further table, but a page of 1 GB or of 2 MB.
- bits 12 to 51: the address of the next table or of the page. All other bits are 0 in this address.

Write two functions and a class.

- `split(address)` returns `(indices, offset)` with a list of the four indices.
- `walk(memory, root, address)` starts with the first table at the address `root` and returns a `Page(virtual, physical, size, writable)`: where the page begins in the program, where in real memory, its size, and whether writing is allowed.
- `Tlb(memory, root, entries=64)` remembers the last `entries` pages. `translate(address, write=False)` returns the real address. `reads` counts the entries of tables that it has read. `flush()` forgets all pages.

### Example

Three tables with one entry in use, and a last one that is full. Then a matrix with 128 rows of 512 numbers, 8 bytes each, is read row by row and column by column. Each row fills one page.

```python
memory = {0x1000 + 8 * 255: 0x2003, 0x2000: 0x3003, 0x3000 + 8 * 2: 0x4003}
memory |= {0x4000 + 8 * i: 0x80000000 + 4096 * i | 3 for i in range(512)}
print(split(0x7F8000403123))
print(hex(walk(memory, 0x1000, 0x7F8000403123).physical))

rows, columns = Tlb(memory, 0x1000), Tlb(memory, 0x1000)
for i in range(128):
    for j in range(512):
        rows.translate(0x7F8000400000 + 8 * (512 * i + j))
for j in range(512):
    for i in range(128):
        columns.translate(0x7F8000400000 + 8 * (512 * i + j))
print(rows.reads, columns.reads)
```

```text output
([255, 0, 2, 3], 291)
0x80003000
512 262144
```

### Rules

- Writing to a page is allowed only if bit 1 is set in all entries on the way.
- In the first and in the fourth table, bit 7 means nothing here and is ignored.
- `translate` raises a `PageFault` for a page that is not there, and for `write=True` if writing is not allowed.
- If the page is in the TLB, nothing is read from the tables, also if they have changed in the meantime. If it is not there, `reads` grows by the number of tables on the way: 4, 3 or 2. A walk that ends with a fault puts nothing into the TLB, and what it adds to `reads` is not looked at.
- If the TLB is full, the page that was not used for the longest time has to go. Each `translate` is a use, also one that raises an error because of writing. A page of 2 MB takes one entry like any other.
- `memory` is not changed.

### Hints

<details>
<summary>Hint 1: cut out nine bits</summary>

`address >> 12` moves the fourth index to the lowest place. `& 511` keeps nine bits. The other three differ in the shift alone.

</details>

<details>
<summary>Hint 2: one loop for all sizes</summary>

Go through the shifts 39, 30, 21, 12. If the walk ends at a shift, the size of the page is `1 << shift`. What are the start of the page and the offset, if you know the size?

</details>

<details>
<summary>Hint 3: finding a page of unknown size in the TLB</summary>

You know the address and not the size of its page. But there are only three sizes. Which key would the page have for each of them?

</details>

## Theory

### Why a tree and not one table

One flat table would need an entry for each of the $2^{36}$ pages: 512 GB for each process. But a program uses a few areas and leaves the rest empty. In the tree, one empty entry in the first table stands for 512 GB that nobody uses, and no table below it exists. The example maps 2 MB with four tables, 16 KB in total.

### What the TLB reaches

With 64 entries and pages of 4 KB, the TLB covers 256 KB. A program that jumps between more pages than that pays the walk again and again, even if all its data are in the cache of the processor. With pages of 2 MB, the same 64 entries cover 128 MB. That is why databases and programs for deep learning ask for large pages.

## Explanation

Row by row, each page is walked once: 128 times 4 reads. Column by column, each access goes to another page than the one before. There are 128 of them and only 64 places, so the page that is needed next has always been thrown out a moment ago, and all 65,536 accesses pay for a full walk. The program does the same additions in another order, and the hardware does 512 times as much work for them.

The TLB does not notice when a table changes. The kernel has to say it, which is what `flush` stands for. If it forgets that, a program goes on writing to a page that belongs to somebody else by now. On a machine with many cores, each has its own TLB, and the one that changes a table has to interrupt all others. This is a reason why `munmap` in a program with many threads is slow.

A real processor also remembers the upper tables, so most walks need one or two reads instead of four, and these mostly hit the cache. It has a second TLB behind the first one, with a few thousand entries. The numbers get smaller, and the shape stays.

Intel and AMD have added a fifth table for machines with very much memory. It adds 9 bits to the address and one read to the walk.

## Afterwards

<details>
<summary>Into which parts does x86-64 cut an address of 48 bits?</summary>

Four indices of 9 bits, one for each level of tables, and an offset of 12 bits in the page of 4,096 bytes.

</details>

<details>
<summary>Why is the page table a tree?</summary>

Most of the address space is empty. An empty entry high up in the tree stands for a large area, and no tables have to exist for it.

</details>

<details>
<summary>What do larger pages gain?</summary>

One entry of the TLB covers 512 times as much memory, so there are fewer misses, and a walk is one read shorter.

</details>
