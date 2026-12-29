---
name: sys-shadow-memory
title: Which bad access is found, and which is not? (AddressSanitizer)
tags: [C, memory, debugging]
difficulty: Advanced
---

## Statement

A program in C that writes behind the end of its block goes on as if nothing had happened. AddressSanitizer finds it: it keeps a second memory, the *shadow*, in which one byte describes 8 bytes of the real one, and it looks there before every access.

| shadow byte | the 8 bytes it stands for |
| --- | --- |
| `0` | all of them may be used |
| `1` to `7` | only so many of them, the first ones |
| `0xFA` | none: a *red zone*, or memory that nobody has asked for |
| `0xFD` | none: this block was freed |

Write two functions and a class. `shadow` is a `bytearray`, and `shadow[i]` stands for the addresses from `8 * i` to `8 * i + 7`.

- `allow(shadow, start, n)` marks `n` bytes from `start` on as usable, and the rest of the last 8 as not usable. `start` is a multiple of 8.
- `first_bad(shadow, start, n)` returns the first address among the `n` from `start` on that must not be used, or `None`.
- `Heap(size, quarantine)` is a memory of `size` bytes, a multiple of 8, with its `shadow`. At first all of it is `0xFA`.
  - `malloc(n)` returns the address of a block. New blocks lie one behind the other, with 16 bytes of red zone in front of each: the first one is at 16, and the next one begins 16 bytes behind the end of the last one, whose size is rounded up to a multiple of 8.
  - `free(address)` marks all bytes of the block, also those of the rounding, with `0xFD`. The block goes to the end of a queue, the *quarantine*. If the queue holds more than `quarantine` blocks then, the oldest one leaves it, and `malloc` may give it out again.
  - `access(address, n)` is what stands before each read or write of `n` bytes. It does nothing if all may be used.

A mistake raises `Report(kind, address)`, which is in the starter. `access` reports the first bad address, with the kind `"heap-use-after-free"` if its shadow byte is `0xFD`, and `"heap-buffer-overflow"` otherwise. `free` reports `"double-free"` for a block that is freed already, and `"bad-free"` for an address at which no block begins.

### Example

```python
heap = Heap(200, quarantine=1)
a, b = heap.malloc(13), heap.malloc(20)
print(a, b, heap.shadow[:9].hex(" "))
for address, n in [(a + 8, 8), (a + 40, 1)]:
    try:
        heap.access(address, n)
        print("access to", address - a, "of a: nothing found")
    except Report as report:
        print(report)
```

```text output
16 48 fa fa 00 05 fa fa 00 00 04
heap-buffer-overflow at 29
access to 40 of a: nothing found
```

`a` has 13 bytes. An access to its byte 40 is as wrong as one to its byte 13. But byte 40 lies in `b`, and there the shadow says that all is well.

### Rules

- `malloc` takes a block from the ones that have left the quarantine if one of them has the same rounded size: the one that left first. Otherwise it makes a new one. The size `n` is at least 1, and there is always enough room.
- A block that is given out again is an ordinary block, with the new `n`.
- A block that has left the quarantine stays marked with `0xFD` until it is given out again.
- An access has at least 1 byte, and all its addresses lie in the memory.
- After a report, nothing has changed.
- With `quarantine=0`, a block may be given out again at once.

### Hints

<details>
<summary>Hint 1: may this one address be used?</summary>

`divmod(address, 8)` gives the shadow byte and the place among its 8 bytes. If the byte is from 1 to 7, which places are allowed? The bytes `0xFA` and `0xFD` need no case of their own here, but 0 does.

</details>

<details>
<summary>Hint 2: what the heap has to remember</summary>

For each address at which a block begins: its rounded size, and whether it is in use. The quarantine is a queue of addresses, and so are the blocks that have left it.

</details>

## Theory

### What it cannot see

The shadow knows for each address whether it may be used by *somebody*. It does not know through which pointer the program came. From this follows what is missed:

- *A jump over the red zone.* `a[40]` lands in the next block. Loops that go one step too far are always caught, because they have to cross the red zone.
- *A use after free that comes too late.* As soon as the block has left the quarantine and has a new owner, the old pointer leads to memory that may be used.
- *An overflow inside of a block.* From one field of a structure into the next one, no border is crossed.
- *Reading what nobody has written.* For this there are other tools, Valgrind and MemorySanitizer.

And no tool of this kind says anything about lines that were not run. It finds bugs in runs, not in programs. This is why it is used together with tests and [random inputs](fuzz-coverage-guided).

## Explanation

The shadow byte for a partly usable group is the number of usable bytes, and this makes the check short: place $\ge$ number means bad. The real one is two or three instructions before each access: shift the address by 3, add a constant, compare a byte with 0. Only if it is not 0, more has to be asked. The programs become about twice as slow, and need a few times as much memory.

The table can do without a value for "only the last five", because `malloc` always gives out addresses that are multiples of 8 (in reality of 16).

The quarantine of the real tool holds 256 MB by default. The more it holds, the longer a use after free is caught. With a queue of one block, one more call of `free` and one of `malloc` are enough to hide the mistake, as one of the tests shows.

Newer processors do a part of this in hardware. Memory tagging on Arm processors gives each 16 bytes a tag of 4 bits, and the pointer carries the same tag in its upper bits. There the pointer does say where it comes from, so a jump into another block is found in about 15 of 16 cases.

## Afterwards

<details>
<summary>What does a shadow byte of 5 mean?</summary>

Of the 8 bytes that it stands for, the first five may be used, and the last three not. This happens at the end of a block whose size is no multiple of 8.

</details>

<details>
<summary>Name two mistakes with memory that AddressSanitizer does not find.</summary>

An access that jumps over the red zone into another block that is in use, and an overflow from one field of a structure into the next. Also: a use after free when the block has been given out again, and reading bytes that nobody has written.

</details>

<details>
<summary>What is the quarantine for?</summary>

Freed blocks wait there, marked as not usable, before they are given out again. As long as a block waits, an access through an old pointer is noticed.

</details>
