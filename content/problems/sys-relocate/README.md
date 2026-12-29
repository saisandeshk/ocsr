---
name: sys-relocate
title: Filling the holes in machine code (relocation)
tags: [linking, machine code, bytes]
difficulty: Advanced
---

## Statement

When a C file is compiled, nobody knows yet where its functions and variables will lie in memory. So the compiler leaves a hole of zeros in the machine code for each address that it does not know, and writes a note about it. The linker lays all pieces behind each other, and then it fills the holes. With that, a pile of object files becomes a program that runs.

A piece is a `Section(data, symbols, holes)`: its bytes, a dictionary from each name that it defines to its offset in `data`, and a list of notes `(offset, kind, name, addend)`. With $S$ for the address of the name, $A$ for the addend and $P$ for the address of the hole itself:

| kind | bytes | value |
| --- | --- | --- |
| `"PC32"` | 4 | $S + A - P$, signed: a distance, for calls and for variables |
| `"32"` | 4 | $S + A$, unsigned |
| `"64"` | 8 | $S + A$, unsigned: a pointer among the data |

Write two functions.

- `place(sections, base)` puts the sections behind each other from the address `base` on, each at the next multiple of 16. It returns `(starts, symbols)`: the address of each section, and a dictionary from each name to its address.
- `link(sections, base, others=None)` returns the finished bytes from `base` to the end of the last section. `others` has the addresses of names that lie elsewhere, for example in a library.

### Example

These are the bytes that `gcc -O1` writes for two small files. The first has `return twice(half) + scale;` in `main`, and a pointer `where` to `half`. The function `run` is given: it executes the few instructions that occur here. The program returns 2 · 21 + 5 + 5.

```python
main = bytes.fromhex("4883ec088b3d00000000e8000000000305000000004883c408c3")
twice = bytes.fromhex("8b05000000008d0478c3")
sections = [
    Section(main, {"main": 0}, [(6, "PC32", "half", -4), (11, "PC32", "twice", -4),
                                (17, "PC32", "scale", -4)]),
    Section(twice, {"twice": 0}, [(2, "PC32", "scale", -4)]),
    Section(bytes(8) + bytes([21, 0, 0, 0]), {"where": 0, "half": 8},
            [(0, "64", "half", 0)]),
    Section(bytes([5, 0, 0, 0]), {"scale": 0}, []),
]
starts, symbols = place(sections, 0x401000)
print([hex(start) for start in starts])
image = link(sections, 0x401000)
print(image[:26].hex(" "))
print(run(image, 0x401000, symbols["main"]))
```

```text output
['0x401000', '0x401020', '0x401030', '0x401040']
48 83 ec 08 8b 3d 2e 00 00 00 e8 11 00 00 00 03 05 2b 00 00 00 48 83 c4 08 c3
52
```

### Rules

- `base` is a multiple of 16. The gaps between the sections are filled with zeros, and there is none behind the last one.
- All numbers are written in little endian, the lowest byte first.
- What stood in the hole does not matter. It is overwritten and not added.
- A name that is in no section and not in `others` raises a `KeyError`. If it is in both, the one in the sections counts. No name is defined in two sections.
- If a value does not fit into its 4 bytes, `link` raises an `OverflowError`. For `"PC32"` it has to lie from $-2^{31}$ to $2^{31} - 1$, and for `"32"` from 0 to $2^{32} - 1$.
- The sections that are passed in are not changed. A section can be empty.

### Hints

<details>
<summary>Hint 1: why two passes?</summary>

The first section already mentions a variable of the last one. What do you have to know about all sections before you can fill the first hole?

</details>

<details>
<summary>Hint 2: numbers to bytes</summary>

`int.to_bytes(size, "little", signed=...)` writes a number, and it raises the right error itself if the number does not fit. A `bytearray` can be changed in place, and a slice of it can be replaced.

</details>

## Theory

### Why the addend is −4

`call` stores a distance, and the processor adds it to the address of the next instruction. In `e8 00 00 00 00` the hole has the address $P$, and the next instruction begins 4 bytes later, at $P + 4$. The target has to be $S$, so the hole needs $S - (P + 4) = S - 4 - P$. The compiler knows the $-4$ and writes it down as the addend, and the linker needs no knowledge about instructions.

If bytes follow the hole, the number changes. `cmpl $7, x(%rip)` ends with a byte for the 7. The next instruction begins at $P + 5$, and the addend is $-5$.

### Why distances at all

A distance between two places in the program stays the same if the whole program moves. So code whose holes are all of the kind `"PC32"` can be loaded at any address without another change. A `"64"` is different: `where` holds a real address, and if the program is loaded somewhere else, somebody has to correct it at the start. That is work for the dynamic linker, and it is one reason why a program with large tables of pointers starts more slowly.

## Explanation

`place` has to be done before the first hole is filled, because code refers to what comes later. This is the same reason why an assembler goes over its text twice.

The 4 bytes reach 2 GB in both directions. That is enough inside one program, but a shared library lies far away: the program at `0x401000`, and `libc` somewhere near `0x7ffff7c00000`. No `call` reaches that. One of the tests tries it, and the error is the one that a real linker reports as `relocation truncated to fit`. So a program does not call `printf` directly. It calls a small piece of code nearby, which reads the full address from a table of 8-byte pointers. [The next problem](sys-lazy-binding) is about this table.

The usual mistake is to take the start of the instruction or of the section for $P$. It is the address of the hole.

In a real file the kinds are called `R_X86_64_PC32`, `R_X86_64_32` and `R_X86_64_64`. Calls have a kind of their own, `R_X86_64_PLT32`, with the same formula. It tells the linker that a detour over a piece of code is allowed.

## Afterwards

<details>
<summary>What does a linker write into the hole of a call, and what do the letters mean?</summary>

$S + A - P$: the address of the function, plus the addend, minus the address of the hole. The addend is −4, since the processor counts from the end of the instruction, 4 bytes behind the start of the hole.

</details>

<details>
<summary>Why can code be moved as a whole if it holds only relative addresses?</summary>

Each of them is a distance between two places that move together, so it stays right. Absolute addresses would have to be corrected.

</details>

<details>
<summary>How far does a 32-bit relative call reach?</summary>

About 2 GB forward and backward. Shared libraries lie farther away, so calls to them go through a table with full addresses.

</details>
