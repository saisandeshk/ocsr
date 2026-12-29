---
name: sys-stored-program
title: Program and data in the same memory (fetch, decode, execute)
tags: [machine code, processor, computer systems]
difficulty: Beginner
---

## Statement

A processor knows neither lines nor names. It has a memory full of bytes, a few registers, and one number, the *program counter*, that says at which byte the next instruction begins. It reads the instruction there, moves the counter to the byte behind it, does what the instruction says, and begins again.

This small machine has four registers and a memory of 256 bytes. The first half of an instruction's first byte says what to do. The second half, `r`, is the number of a register. Most instructions have a second byte, `b`.

| first byte | bytes | what it does |
| --- | --- | --- |
| `0x00` | 1 | stop |
| `0x1r` | 2 | register `r` becomes the number `b` |
| `0x2r` | 2 | register `r` becomes the byte in memory at address `b` |
| `0x3r` | 2 | the byte in memory at address `b` becomes register `r` |
| `0x4r` | 2 | register `r` is increased by register number `b` |
| `0x5r` | 1 | register `r` is decreased by 1 |
| `0x6r` | 2 | if register `r` is not 0, go on at address `b` |

Write two functions.

- `step(memory, registers, pc)` runs the one instruction at address `pc`. It changes the two lists and returns the address of the next instruction, or `None` for *stop*.
- `run(program, limit=10_000)` puts the bytes of `program` at address 0 of a memory that is 0 everywhere else, starts at address 0 with all registers 0, and runs until the machine stops. It returns the pair `(registers, memory)`.

### Example

The program multiplies 6 by 7: it adds 6 to register 0, seven times.

```python
program = [
    0x11, 6,     # 0  register 1 = 6
    0x12, 7,     # 2  register 2 = 7
    0x40, 1,     # 4  register 0 += register 1
    0x52,        # 6  register 2 -= 1
    0x62, 4,     # 7  if register 2 is not 0, go to 4
    0x30, 200,   # 9  memory[200] = register 0
    0x00,        # 11 stop
]
registers, memory = run(program)
print(registers, memory[200])
print(run(program[1:])[0])
```

```text output
[42, 6, 0, 0] 42
[0, 0, 0, 0]
```

The last line runs the same bytes without the first one. Now `6` is read as an instruction, `0x06`, whose first half is 0.

### Rules

- `memory` is a list of 256 numbers from 0 to 255, and `registers` is a list of 4. All of them stay between 0 and 255: after 255 comes 0, and before 0 comes 255.
- A first byte whose first half is 0 stops the machine, whatever its second half is. For a first half above 6, `step` raises a `ValueError`, and has changed nothing.
- Only the last two bits of `r` choose the register, so `0x57` means register 3. The same holds for the register number `b` in `0x4r`.
- The address behind 255 is 0, for the program counter and for the second byte of an instruction.
- If the machine has not stopped after `limit` instructions, `run` raises a `TimeoutError`. The *stop* counts as one of them.
- `program` is not changed, and has at most 256 bytes.

### Hints

<details>
<summary>Hint 1: two halves of a byte</summary>

`divmod(byte, 16)` gives both at once.

</details>

<details>
<summary>Hint 2: where does the next one begin?</summary>

Work out the address behind this instruction before you do anything else. All instructions but two return exactly that. Which two?

</details>

<details>
<summary>Hint 3: a run needs to know very little</summary>

`run` has to know nothing about instructions. It calls `step` with the address that the last call gave back.

</details>

## Theory

### One memory for both

Nothing in the memory says whether a byte is an instruction or a number. The byte at address 1 in the example is the 6 that gets multiplied, because the program counter jumps over it. If the counter pointed there, it would be an instruction.

This has three consequences that you meet again and again:

- A program can be loaded, copied and sent like any other data. A compiler is a program that writes numbers, and they become instructions later.
- A program can write into its own instructions. One of the tests does it.
- Whoever gets a program to run its input as instructions controls the machine. Many attacks were built on that, and so memory is marked today: a page can be written or executed, and as a rule not both.

## Explanation

`step` first computes the address behind the instruction, as a real processor does. A jump then replaces this address, and everything else leaves it as it is. On x86-64 a jump is even written as a distance from the address *behind* the jump, because the counter already stands there.

The usual mistake is to increase the counter by 1 in `run`, or by 2 for everything. The instructions differ in length, so only the one who has decoded an instruction knows where the next one begins. In x86-64 they have 1 to 15 bytes. A disassembler that begins one byte too late shows other instructions, which look as real as the right ones.

Nearly all that a real processor's instructions do is of these kinds: move a number, compute, and jump if something holds. This machine lacks more memory and comfort. A simulator for the real ones is the same loop, with more lines in the table.

## Afterwards

<details>
<summary>What does the program counter hold while an instruction is executed?</summary>

The address of the next one, right behind it. A jump puts another address in its place.

</details>

<details>
<summary>How does a processor know whether a byte is an instruction or a number?</summary>

It does not. A byte is an instruction if the program counter leads there, and data if an instruction reads or writes it.

</details>
