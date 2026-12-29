---
name: sys-backtrace
title: Who called whom? (a backtrace from raw memory)
tags: [debugging, stack, x86-64]
difficulty: Intermediate
---

## Statement

The program has crashed, and a debugger prints which function was called by which, back to `main`. Nobody has written this down. It has to be read out of the stack, from bare numbers.

Every function here begins with `push %rbp` and `mov %rsp, %rbp`. So `%rbp` holds the address of the *frame* of the current function, and these two things lie there:

| address | what is there |
| --- | --- |
| `rbp` | the `%rbp` of the caller, which is the address of the caller's frame |
| `rbp + 8` | the *return address*: where the caller goes on |

Write two functions. `symbols` is a dictionary from the names of the functions to the addresses at which their code begins.

- `where(address, symbols)` returns the pair of the name of the function in whose code an address lies, and how many bytes behind its beginning. The code of a function reaches up to the beginning of the next one. For an address before the first function it returns `("?", address)`.
- `backtrace(memory, rip, rbp, symbols)` returns the list of such pairs, from the function that is running now to the outermost one. `rip` is the address of the instruction that was about to be executed. `memory` is a dictionary from addresses to numbers of 64 bits.

### Example

```python
symbols = {"main": 0x1200, "add": 0x1100, "count": 0x1140}
memory = {
    0x7F00: 0x7F30, 0x7F08: 0x1161,  # frame of add: called from count
    0x7F30: 0x7F60, 0x7F38: 0x1234,  # frame of count: called from main
    0x7F60: 0, 0x7F68: 0x9999,       # frame of main: the first one
}
for name, behind in backtrace(memory, 0x110A, 0x7F00, symbols):
    print(f"{name}+{behind}")
```

```text output
add+10
count+33
main+52
```

### Rules

- The first entry is found with `rip`. Each other one is found with a return address.
- A return address points to the instruction *behind* the `call`. If the `call` is the last instruction of a function, because the function that it calls never returns, this address already belongs to the next function. So look up the name for the return address minus 1. The number of bytes counts to the return address itself, not to the one before it.
- The way ends at a frame whose saved `%rbp` is 0. That frame's own return address leads out of the program and is not looked at.
- The stack may be damaged. A caller's frame lies at a larger address than that of the function that it called. If the saved `%rbp` is not larger than the current one, or if a needed address is not in `memory`, return what has been found up to there. The entry of the return address at `rbp + 8` still counts if the saved `%rbp` at `rbp` is not 0 and both can be read.
- `symbols` is not sorted.

### Hints

<details>
<summary>Hint 1: which function is it?</summary>

Among all functions that begin at or before the address, the one that begins last.

</details>

<details>
<summary>Hint 2: a linked list</summary>

The saved `%rbp` of each frame is the address of the next one. This is a linked list whose end is marked with 0. What do you take along from each element?

</details>

<details>
<summary>Hint 3: the order of the questions in a round</summary>

Read both numbers of the frame, if they are there. Is the saved one 0? Then stop. Add the entry for the return address. Only then look whether the saved one leads further up.

</details>

## Theory

### How the list is made

`call` pushes the return address, and `push %rbp` puts the old frame address directly below it. With `mov %rsp, %rbp`, the register points to this pair. So each function adds one element at the front of a list, with two instructions, and takes it away at its end.

```text
0x7F68  return address of main
0x7F60  0                          <- frame of main
  ...   variables of main
0x7F38  0x1234  (back into main)
0x7F30  0x7F60                     <- frame of count
  ...   variables of count
0x7F08  0x1161  (back into count)
0x7F00  0x7F30                     <- frame of add, rbp
```

## Explanation

The subtraction of 1 is a detail that debuggers have learned the hard way. `abort()` and `exit()` never return, so the compiler puts nothing behind their call. If this was the last thing in the function, the return address is the first byte of the next function, and the backtrace would name a function that was never called.

The test for a rising address is needed because a broken program is the usual case here. A buffer overflow may have written over the saved `%rbp`. Without the test, one follows a number that means nothing, or walks in a circle.

With optimization, `gcc` leaves `%rbp` out and uses it like any other register. Then there is no list. The debugger needs tables that say for each address in the code how far away the return address is. They lie in the section `.eh_frame` of the file, and exceptions in C++ use the same tables. Reading them is slow. This is why several Linux distributions compile with frame pointers again: a profiler that asks a thousand times in a second "who called this?" can follow a list, and it cannot interpret tables.

## Afterwards

<details>
<summary>What lies at the address in %rbp, and what 8 bytes above it?</summary>

The `%rbp` of the caller, and above it the return address. The first is the link to the next frame, and the second says where in the caller the call stands.

</details>

<details>
<summary>Why does a debugger look up the function of a return address minus 1?</summary>

The return address points behind the `call`. If the `call` is the last instruction of its function, this is already the first byte of another one.

</details>
