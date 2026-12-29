---
name: sys-x86-loop
title: Run what the compiler has written (an x86-64 interpreter)
tags: [machine code, x86-64, simulation]
difficulty: Advanced
---

## Statement

`sum += a[i]` in a loop becomes four instructions. To read such a listing with confidence, one builds the machine that runs it. A dozen instructions are enough for most loops.

This is the notation that `gcc -S` prints. Every instruction here ends in `q`, so it works on 64 bits. The source stands first, and the destination last.

| instruction | what it does | flags |
| --- | --- | --- |
| `movq S, D` | D becomes S | stay |
| `leaq M, D` | D becomes the *address* of M, and nothing is read | stay |
| `addq S, D`, `subq S, D`, `andq S, D` | D becomes D + S, D - S, D & S | all four |
| `cmpq S, D`, `testq S, D` | like `subq` and `andq`, and D stays as it was | all four |
| `imulq S, D` | D becomes D * S | stay |
| `incq D`, `decq D` | D becomes D + 1, D - 1 | all but `CF` |

An operand is `$5` for a number, `%rax` for a register, or a place in memory, `D(B,I,S)`. Its address is $D + B + I \cdot S$, where $B$ and $I$ are registers, and $S$ is 1, 2, 4 or 8. Every part may be missing: `(%rdi)`, `8(%rdi)`, `(%rdi,%rsi)`, `(,%rsi,8)`, `-8(%rdi,%rsi,4)`.

Write three functions.

- `address(operand, registers)` returns the address of a place in memory.
- `execute(line, registers, memory, codes)` does one instruction of the table, and changes the three dictionaries.
- `run(program, registers, memory, limit=10_000)` runs a listing from its first line until `ret`. It knows labels, `jmp`, and the conditional jumps of `taken`. It returns how many instructions were run, with all jumps and the `ret`.

### Example

`long sum(long *a, long n)` gets `a` in `%rdi` and `n` in `%rsi`, and leaves its result in `%rax`.

```python
program = """
    movq    $0, %rax
    leaq    (%rdi,%rsi,8), %rdx
    jmp     .L2
.L3:
    addq    (%rdi), %rax
    addq    $8, %rdi
.L2:
    cmpq    %rdx, %rdi
    jne     .L3
    ret
"""
registers = new_registers(rdi=1000, rsi=3)
memory = {1000: 7, 1008: 20, 1016: 15}
print(run(program, registers, memory), "instructions, sum", registers["rax"])
print(address("-8(%rdi,%rsi,8)", new_registers(rdi=1000, rsi=3)))
```

```text output
18 instructions, sum 42
1016
```

The index `i` is gone. The compiler lets the pointer walk, and compares it with the address behind the last element.

### Rules

- `registers` has the 16 names without the percent sign. Its values and those of `memory` are patterns: whole numbers from 0 to $2^{64} - 1$. -1 is $2^{64} - 1$. All arithmetic wraps around, also that of addresses.
- `memory` is a dictionary from addresses to 64 bits. Reading an address that is not there raises a `KeyError`. Writing to it makes it.
- `codes` holds the condition codes of the [last problem](sys-condition-codes). In `cmpq S, D`, the comparison is that of D with S: `jl` is taken if D is smaller. At the start of a run all four are 0.
- Numbers may be negative or hexadecimal: `$-1`, `$0x10`, `-0x8(%rbp)`. `int(text, 0)` reads both.
- A label stands on a line of its own and ends with a colon. It is no instruction. Several may follow each other.
- `execute` raises a `ValueError` for an instruction that is not in the table, and so does `run` for one that it does not know either.
- If no `ret` has come after `limit` instructions, `run` raises a `TimeoutError`.
- `parts` and `new_registers` are in the starter.

### Hints

<details>
<summary>Hint 1: two small helpers</summary>

`read(operand)` returns the 64 bits of a number, a register or a place in memory. `write(operand, value)` puts them into a register or into the memory. With these two, each instruction is a line or two.

</details>

<details>
<summary>Hint 2: the order of the operands</summary>

`flags("sub", a, b)` computes `a - b`. `subq S, D` computes `D - S`. So which operand is `a`?

</details>

<details>
<summary>Hint 3: labels first</summary>

Go through the listing once before the run. Number the instructions, and note for each label the number of the instruction behind it. A jump then sets the number of the next instruction.

</details>

## Theory

### Why lea exists

An address in the form $D + B + I \cdot S$ is computed for each access to an array, so early processors had a separate circuit for it. `leaq` gives the result of this circuit to everybody: it computes the address and does not go to the memory. Compilers use it for ordinary arithmetic. `leaq (%rdi,%rdi,2), %rax` is $3x$, and it leaves the flags alone.

### What a loop looks like

At the bottom of the loop stands a comparison and a jump back. A `while` needs a question before the first round too, so gcc puts a `jmp` to this comparison in front, or a copy of the question. If you look for the loops in a listing, look for jumps to a smaller address.

## Explanation

`execute` knows no labels and `run` knows no arithmetic. So the next problem can use `execute` as it is and build `call` and `ret` around it.

The two mistakes that hurt most: to forget that `cmpq` has its operands the other way round, which turns `jl` into `jg`, and to let `incq` change `CF`. The second one matters where a loop adds numbers of more than 64 bits, and carries `CF` from one round to the next.

A real `imulq` changes the flags as well: `CF` and `OF` say whether the product has fitted, and the other two are undefined. Compilers do not read them, so they are left out here.

Counting instructions is not measuring time. A modern processor runs several of them in one cycle, and one that reads from the memory may take hundreds of cycles. But for one question the count is right: how much work does the loop do for each element?

## Afterwards

<details>
<summary>What does leaq 8(%rdi,%rsi,4), %rax do, and what does movq do with the same operands?</summary>

`leaq` puts the number $8 + \text{rdi} + 4 \cdot \text{rsi}$ into `%rax`. `movq` reads the 8 bytes at this address.

</details>

<details>
<summary>After cmpq %rsi, %rdi, when is jl taken?</summary>

If `%rdi` is smaller than `%rsi`, read as signed numbers. In this notation the comparison is the second operand with the first.

</details>

<details>
<summary>How do you recognize a loop in machine code?</summary>

By a jump, mostly a conditional one, to an address before it.

</details>
