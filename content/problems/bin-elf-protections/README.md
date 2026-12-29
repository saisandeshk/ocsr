---
name: bin-elf-protections
title: What protects this program? Its file tells (ELF)
tags: [security, binary, parsing]
difficulty: Intermediate
---

## Statement

A program on Linux is a file in the format ELF. Before it runs, the kernel reads a table in it: which parts of the file belong into memory, and what may be done with each, read, write or execute. The same table shows how well the program is protected against its own mistakes. If somebody hands you a program, these are the first things to look at, before you start it.

You write the reader, for files of 64 bits with the least significant byte first. The file begins with this header:

| at | size | what |
| --- | --- | --- |
| 0 | 4 | the bytes `7f 45 4c 46`, that is `\x7fELF` |
| 4 | 1 | 2 for 64 bits |
| 5 | 1 | 1 for "least significant byte first" |
| 16 | 2 | kind: 2 is a program with a fixed address, 3 one that can be loaded anywhere |
| 32 | 8 | where in the file the table of segments begins |
| 54 | 2 | size of one entry of the table, always 56 here |
| 56 | 2 | number of entries |

The header is 64 bytes long. In an entry of the table, counted from its beginning:

| at | size | what |
| --- | --- | --- |
| 0 | 4 | type: 1 is a part to be loaded, `0x6474e551` the stack, `0x6474e552` a part that is made read-only after the start |
| 4 | 4 | flags, a sum of 1 (execute), 2 (write) and 4 (read) |
| 8 | 8 | where the part begins in the file |
| 32 | 8 | its size in the file |
| 40 | 8 | its size in memory |

- `segments(data)` returns the table as a list of `Segment(type, flags, offset, in_file, in_memory)`, which is given.
- `protections(data)` returns a dictionary with four `bool`:
  - `"any_address"`: the kind is 3.
  - `"stack_not_executable"`: there is an entry for the stack, and it has no flag 1.
  - `"no_writable_code"`: no part to be loaded has both flags 1 and 2.
  - `"read_only_after_start"`: there is an entry of the type `0x6474e552`.

The file can come from anybody. Nothing in it is true until you have checked it.

### Example

`make(kind, entries)` is given. It builds a small file from the type, the flags and the content of each part.

```python
LOAD, STACK, RELRO = 1, 0x6474E551, 0x6474E552
parts = [(LOAD, 5, b"code"), (LOAD, 6, b"data"), (STACK, 6, b""), (RELRO, 4, b"")]
new = make(3, parts)
old = make(2, [(LOAD, 7, b"code and data")])
print(segments(old))
for name, found in protections(new).items():
    print(f"{name:22} {found!s:5} {protections(old)[name]}")
try:
    segments(new[:200])
except ValueError as error:
    print("refused")
```

```text output
[Segment(type=1, flags=7, offset=120, in_file=13, in_memory=13)]
any_address            True  False
stack_not_executable   True  False
no_writable_code       True  False
read_only_after_start  True  False
refused
```

### Rules

- `segments` raises a `ValueError`, and no other error, if one of these holds:
  - the file is shorter than its header, or does not begin with the four bytes, or is not of 64 bits with the least significant byte first;
  - the table is not empty, and an entry has another size than 56, or the table does not lie completely inside the file;
  - a part, of whatever type, does not lie completely inside the file;
  - a part to be loaded is larger in the file than in memory.
- `protections` raises the same errors for the same files.
- The entries stay in their order. A part of size 0 lies inside if it begins at the end of the file or before.
- Of several entries for the stack, each must be without flag 1.

### Hints

<details>
<summary>Hint 1: reading numbers</summary>

`int.from_bytes(data[at:at + size], "little")` reads one number. `struct.unpack_from("<IIQ", data, at)` reads several in one go: `H` has 2 bytes, `I` has 4 and `Q` has 8. Four bytes that you do not need are skipped with `4x`.

</details>

<details>
<summary>Hint 2: check first, then read</summary>

Where does the table end? Compute that from its beginning and the number of entries, and compare it with the length of the file before you read the first entry.

</details>

<details>
<summary>Hint 3: which end to compare</summary>

`offset < len(data)` says nothing about the end of the part. In C, `offset + size > length` has a trap as well, for sizes close to $2^{64}$. Which form of the comparison does not add anything?

</details>

## Theory

### What the four answers mean

All four assume that a mistake in the program lets somebody write where they should not. They decide what can be made of it.

*The stack is not executable, and no code is writable.* Memory is either data or code. What a stranger sends is data, and the processor refuses to execute it. The rule is known as "W xor X".

*Any address.* If the program lies at a new address each time it is started, nobody outside knows where anything is. A program of kind 2 is always at the same one, and the system can move only the stack and the libraries.

*Read-only after the start.* A program has a table with the addresses of the library functions that it uses. It must be writable for a moment, when the addresses are filled in. After that, nobody has a reason to change it. The entry says which piece to lock.

## Explanation

The reader trusts no number from the file. The number of entries, the place of the table, and the place and size of each part have been written by somebody, and each of them can point behind the end. A program that reads files is often the first thing that a stranger's bytes meet, and it often runs with many rights. The kernel is an example.

In Python, integers have no limit, so `offset + size > len(data)` is right. In C, the sum of two numbers of 64 bits can wrap around and become small. Then the check passes, for a part that begins far outside. The form without a sum is safe in every language: `size > length` or `offset > length - size`.

The tools for this are `readelf -l`, which prints the table, and `checksec`, which gives the answers. They look at some more: whether functions guard their way back with [a canary](bin-stack-canary), which is seen from the name `__stack_chk_fail` in the list of functions, and whether the table of addresses is locked completely or in part.

A missing entry for the stack has a history. For a long time it meant "executable", because old programs did not know about the entry. So here it counts as not protected.

A "yes" for all four does not mean that a program has no mistakes. It means that they are harder to use.

## Afterwards

<details>
<summary>Why should no part of the memory be writable and executable at the same time?</summary>

Then somebody who can write there can also have it executed. If data can never be code, what a stranger sends is never run.

</details>

<details>
<summary>What does it help that a program can be loaded at any address?</summary>

The addresses change with each start. Whoever wants to misuse a mistake has to know where things are, and cannot look it up in the file.

</details>

<details>
<summary>A file says: "the part begins at byte 4,000 and has 500 bytes". What do you check?</summary>

That the end lies inside the file, and not only the beginning. In C also that the sum of the two numbers does not wrap around.

</details>
