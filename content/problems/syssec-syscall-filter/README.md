---
name: syssec-syscall-filter
title: A small program that judges every system call (seccomp)
tags: [security, operating systems, sandbox]
difficulty: Advanced
---

## Statement

A program that decodes pictures needs to read, to write and to take memory. If a broken picture takes control of it, it should not be able to open a network connection or start other programs. All of that goes through system calls, and Linux lets a program give up most of them for good. It hands the kernel a filter, a tiny program that runs before each call. Browsers and containers do this.

The kernel has to run a program from a stranger, so the machine for it is made very small. A filter is a list of instructions, which are tuples:

| instruction | meaning |
| --- | --- |
| `("load", field)` | put `call[field]` into the only register; `field` is `"arch"` or `"nr"` |
| `("jeq", value, yes, no)` | skip the next `yes` instructions if the register is equal to `value`, otherwise the next `no` |
| `("jge", value, yes, no)` | the same with "greater than or equal" |
| `("ret", verdict)` | stop with this verdict, a string |

`call` is a dictionary with the kind of processor, `"arch"`, and the number of the call, `"nr"`.

- `run(program, call)` returns the verdict and the number of instructions that were executed, as a tuple. The `ret` counts too.
- `verify(program)` returns `True` if the kernel can accept the filter: it has at least one instruction and all of them are known, every jump lands inside the program, and the last instruction is a `ret`.
- `build(verdicts, default, arch)` makes a filter. `verdicts` is a dictionary from call numbers to verdicts. All other numbers get `default`, and a call with another `arch` gets `"kill"`, whatever its number.

Every system call pays for the filter. So for $n$ numbers, no call may execute more than $\lceil \log_2 n \rceil + 5$ instructions.

### Example

A filter written by hand, and one for 300 numbers. The last line is a program that does not end inside itself.

```python
by_hand = [
    ("load", "nr"),
    ("jeq", 1, 0, 1),
    ("ret", "allow"),
    ("ret", "error"),
]
print(run(by_hand, {"arch": 62, "nr": 1}), run(by_hand, {"arch": 62, "nr": 2}))
program = build({3 * i: "allow" for i in range(300)}, "error", arch=62)
print(verify(program), len(program))
for arch, nr in ((62, 897), (62, 898), (3, 0)):
    print(run(program, {"arch": arch, "nr": nr}))
print(verify([("jeq", 1, 0, 2), ("ret", "allow")]))
```

```text output
('allow', 3) ('error', 3)
True 1203
('allow', 14)
('error', 14)
('kill', 3)
False
```

A filter that asks for one number after the other would need up to 304 instructions, for each call.

### Rules

- `verify` accepts only the four instructions, each with its exact number of parts, and only the two fields. A jump needs whole numbers of at least 0 for `yes` and `no`, and both must land on an instruction of the program. It returns `False` for everything else and raises nothing. Programs are lists of tuples, and the first part of each tuple is a string.
- `run` gets only programs that `verify` accepts.
- The filter that `build` makes is accepted by `verify`. `verdicts` may be empty.
- How long the filter is does not matter, up to $4n + 10$ instructions.
- The order of the numbers in `verdicts` means nothing, and `verdicts` is not changed.

### Hints

<details>
<summary>Hint 1: where a jump lands</summary>

Without a jump, the next instruction is at `at + 1`. With a jump over `k` instructions, it is at `at + 1 + k`. How large may this be at most?

</details>

<details>
<summary>Hint 2: cut the numbers in half</summary>

Sort them. One `jge` with the middle one says in which half to go on. The program for a half is made by the same function. How many instructions have to be skipped to get to the upper half?

</details>

<details>
<summary>Hint 3: when one number is left</summary>

Then a `jeq` decides between its verdict and the default. That makes two instructions behind it, each of them a `ret`. Never leave out this last question: the halves only say where the number *would* be.

</details>

## Theory

### Why such a filter always ends

No program can say of every other program whether it ends. The kernel does not need that: it accepts only programs for which it is plain to see. `yes` and `no` are never negative, so each step goes to a later instruction. Each instruction runs at most once. So a filter with $n$ instructions takes at most $n$ steps. And since no jump leaves the program and the last instruction is a `ret`, every way through it ends in one.

A loop would make the machine more useful, and this proof impossible. The restriction is the feature.

### How many steps the search takes

With $n$ numbers, each `jge` leaves at most half of them, rounded up. After $\lceil \log_2 n \rceil$ of them one is left. Add the `jeq` and the `ret`, and in front the loading and checking of `arch` and the loading of `nr`: $\lceil \log_2 n \rceil + 5$.

## Explanation

The filter must ask for `arch` first. A processor with 64 bits can also run calls of its older 32-bit relative, and there the same number means another call. On x86, number 11 is `munmap` in the one and `execve` in the other. A filter that looks only at the number can allow the one and get the other.

The default matters more than the list. If it says "allow", then each new version of the kernel opens doors that nobody has thought of. A filter should name what the program needs, and refuse the rest.

The library that most programs use for this, libseccomp, wrote one question after the other for a long time. For containers with some hundred allowed calls this could be measured, and since version 2.5 it can build a search tree like yours.

Real filters also see the arguments of a call, but only as numbers. If an argument is an address, such as that of a file name, the filter cannot follow it. And if it could, another thread might change the name after the check and before the use. So "open, but only below this folder" needs other means.

The same machine once was made for something else: to choose network packets, in 1992. Its grown-up successor eBPF has a verifier too. It allows certain loops, and to prove that they end it needs many thousand lines.

## Afterwards

<details>
<summary>How can the kernel be sure that a filter from a stranger ends?</summary>

Jumps go only forward and stay inside the program, and the last instruction returns. So each instruction runs at most once.

</details>

<details>
<summary>Why does a filter have to check the kind of processor?</summary>

The numbers of system calls differ between them. The same number may be harmless in one and start a program in the other.

</details>

<details>
<summary>Should a filter list what is forbidden or what is allowed?</summary>

What is allowed. The kernel gets new calls with time, and a list of forbidden ones does not know them.

</details>
