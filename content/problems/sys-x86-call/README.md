---
name: sys-x86-call
title: How a function finds its way back (call, ret and the stack)
tags: [machine code, x86-64, recursion]
difficulty: Advanced
---

## Statement

A function can be called from a hundred places, and it returns to the right one each time. It can call itself, and each call has its own variables. The processor knows nothing about functions. It has four instructions that work on a piece of memory, the *stack*, and one register, `%rsp`, that holds the address of its top. The stack grows toward smaller addresses.

| instruction | what it does |
| --- | --- |
| `pushq S` | `%rsp` becomes 8 smaller, then S is written to the address in `%rsp` |
| `popq D` | the value at the address in `%rsp` is read, `%rsp` becomes 8 larger, then D becomes the value |
| `call label` | pushes the address of the instruction behind the `call`, and goes to the label |
| `ret` | pops an address, and goes there |

The address of an instruction is its number in the listing here: the first one is 0. Labels are not counted. None of the four changes the flags.

Write three functions.

- `push(registers, memory, value)` and `pop(registers, memory)` do the work on the stack. `pop` returns the value.
- `run(program, start, registers, memory, limit=100_000)` calls the function at the label `start`: it pushes the address `END`, runs from the label on, and stops as soon as a `ret` leads to `END`. It returns how many bytes the stack had grown at its deepest, counted from the `%rsp` at the beginning.

### Example

The factorial, as `gcc` writes it without much optimization. Each call saves the `%rbx` of its caller and keeps its own `n` there.

```python
program = """
fact:
    pushq   %rbx
    movq    %rdi, %rbx
    movq    $1, %rax
    cmpq    $1, %rdi
    jle     .L1
    leaq    -1(%rdi), %rdi
    call    fact
    imulq   %rbx, %rax
.L1:
    popq    %rbx
    ret
"""
for n in (1, 5, 20):
    registers = new_registers(rdi=n, rsp=0x7000)
    deepest = run(program, "fact", registers, {})
    print(registers["rax"], "with", deepest, "bytes of stack")
```

```text output
1 with 16 bytes of stack
120 with 80 bytes of stack
2432902008176640000 with 320 bytes of stack
```

Each call costs 16 bytes: 8 for the address to return to, and 8 for the saved register.

### Rules

- The rest is as in the [last problem](sys-x86-loop), whose `execute`, `parts` and `new_registers` are loaded in the starter: all other instructions, labels, `jmp`, conditional jumps, the errors, and the flags, which are 0 at the start.
- `memory` is a dictionary from addresses to 64 bits. `pop` and `ret` leave what they have read where it is.
- `pushq` takes a number, a register or a place in memory, and `popq` a register or a place in memory. `pushq %rsp` pushes the value from before.
- The deepest point counts the pushed `END` too, so it is at least 8. An `subq $24, %rsp` that makes room for variables counts like a push.
- After the run, `%rsp` is what it was at the beginning, if the program is correct. If a `ret` pops an address at which no instruction stands, `run` raises an `IndexError`.
- `limit` counts all instructions. After more than `limit` of them, `run` raises a `TimeoutError`.

### Hints

<details>
<summary>Hint 1: one instruction out of two others</summary>

Say `call label` with `push` and a jump. Say `ret` with `pop` and a jump. Which number does `call` push, if the counter already stands on the next instruction?

</details>

<details>
<summary>Hint 2: the four are not in execute</summary>

`pushq` has to read its operand, and `execute` can do that for you: `movq S, D` copies any operand into any place. Which `D` do you need after `%rsp` was moved, and what about `pushq %rsp`?

</details>

<details>
<summary>Hint 3: when to look at the depth</summary>

`%rsp` can be changed by any instruction. So look at it after each one.

</details>

## Theory

### Why a stack

The calls of a program are nested: the function that was called last returns first. So what has to be remembered for each call is needed in the opposite order in which it was written, and this is a stack. No call has to look for its place, since everything it owns lies at known distances from `%rsp`.

This is also why recursion needs nothing special. The two calls `fact(5)` and `fact(4)` run the same instructions, and each has its own 16 bytes.

### Who saves what

There are 16 registers for all functions together, so there has to be an agreement. The one on Linux says: a function may change `%rax`, `%rcx`, `%rdx`, `%rsi`, `%rdi` and `%r8` to `%r11` as it likes. `%rbx`, `%rbp` and `%r12` to `%r15` have to hold the same values at the end as at the beginning. So `fact` may use `%rbx` across the call, because the function it calls will put it back. In return it has to save the one of its own caller first.

## Explanation

`call` is a push and a jump, and `ret` is a pop and a jump. Nothing checks that the address on the stack is the one that `call` wrote. This is the whole secret of a buffer overflow: whoever can write there decides where the program goes on. One of the tests does that. [A guard in front of it](bin-stack-canary) is one defense. Newer processors have a second one, a separate stack only for return addresses, with which each `ret` is compared.

`popq` reads and moves, but it does not erase. The values of old calls stay in the memory until somebody writes over them. That is what you find when you read a local variable that nobody has set.

If a function ends with a call whose result it returns unchanged, it does not need its own frame any more. The compiler then writes a `jmp` instead of `call` and `ret`. With that, a recursion runs in constant space. The example cannot do this, because it still has to multiply after the call.

The stack of a program on Linux has 8 MB by default. With 16 bytes per call that is enough for half a million nested calls, and with an array of 1,000 numbers in each call only for about a thousand.

## Afterwards

<details>
<summary>What do call and ret do, said with push, pop and a jump?</summary>

`call` pushes the address of the instruction behind it and jumps to the function. `ret` pops an address and jumps there.

</details>

<details>
<summary>What does it mean that %rbx is callee-saved?</summary>

A function that uses `%rbx` has to restore its old value before it returns. So its caller may keep something there across the call.

</details>

<details>
<summary>In which direction does the stack grow on x86-64, and what does pushq do first?</summary>

Toward smaller addresses. `pushq` first makes `%rsp` smaller by 8, and then writes there.

</details>
