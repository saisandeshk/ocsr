---
name: sys-condition-codes
title: One subtraction answers ten questions (condition codes)
tags: [machine code, integers, x86-64]
difficulty: Intermediate
---

## Statement

A processor has no instruction "if a is smaller than b". It subtracts, throws the result away, and keeps four bits that say how it went. The jump that follows looks at these bits. That way the same `cmp` serves for "less", "equal" and "at least", and for numbers with a sign and without one.

Two operands of $w$ bits come as patterns from 0 to $2^w - 1$. The result is a pattern too: the lowest $w$ bits. The four *condition codes* are

| flag | 1 if |
| --- | --- |
| `CF` | read as *unsigned* numbers, the exact result does not fit: a sum is too large, a difference is negative |
| `ZF` | the result is 0 |
| `SF` | the highest bit of the result is 1 |
| `OF` | read as *signed* numbers, the exact result does not fit |

Write two functions.

- `flags(operation, a, b, w=64)` returns the pair of the result and a dictionary with the four flags, each 0 or 1. The operation is `"add"` for $a + b$, `"sub"` for $a - b$, or `"and"` for `a & b`, which sets `CF` and `OF` to 0.
- `taken(jump, codes)` says whether a jump is taken with these flags. After `sub` or `cmp` with $a$ and $b$, it has to be the answer to the question in the table:

| jumps | taken if | read as |
| --- | --- | --- |
| `je`, `jne` | $a = b$, $a \ne b$ | |
| `jl`, `jle`, `jg`, `jge` | $a < b$, $a \le b$, $a > b$, $a \ge b$ | signed numbers |
| `jb`, `jbe`, `ja`, `jae` | $a < b$, $a \le b$, $a > b$, $a \ge b$ | unsigned numbers |
| `js`, `jns` | the result is negative, is not negative | signed number |

### Example

With 8 bits, the pattern 200 is 200 or -56, depending on who reads it.

```python
result, codes = flags("sub", 200, 100, w=8)
print(result, codes)
print([jump for jump in ("ja", "jb", "jg", "jl", "js") if taken(jump, codes)])
print(flags("add", 127, 1, w=8))
```

```text output
100 {'CF': 0, 'ZF': 0, 'SF': 0, 'OF': 1}
['ja', 'jl']
(128, {'CF': 0, 'ZF': 0, 'SF': 1, 'OF': 1})
```

The difference is 100, so its sign says "not negative". But $-56 - 100$ is $-156$, and that does not fit. `OF` tells the jump `jl` not to believe the sign.

### Rules

- `taken` sees only the flags. It has to give an answer for each of the 16 combinations, also for those that no subtraction makes.
- `taken` returns a `bool`. An unknown jump raises a `ValueError`.
- `a` and `b` are at least 0 and below $2^w$. $w$ is any number from 2 on.
- The keys of the dictionary are `"CF"`, `"ZF"`, `"SF"` and `"OF"`, in this order.

### Hints

<details>
<summary>Hint 1: twice the same sum</summary>

Compute the exact result twice with Python's numbers: once with the two patterns as they are, and once with the signed numbers for which they stand. In which range does each of the two have to lie?

</details>

<details>
<summary>Hint 2: when does the sign tell the truth?</summary>

If the signed difference fits, then `SF` says whether it is negative, and that means $a < b$. If it does not fit, the sign is wrong. So how do `SF` and `OF` give the answer together?

</details>

<details>
<summary>Hint 3: five questions, not ten</summary>

`jge` is the opposite of `jl`, and `jg` the opposite of `jle`. The names of the unsigned ones are related in the same way.

</details>

## Theory

### Why SF alone is not enough

Let $d = a - b$ be the exact signed difference. It lies between $-2^w + 1$ and $2^w - 1$, and the result is $d$ modulo $2^w$, read as a signed number. If $d$ fits, both agree. If it does not fit, the result is off by exactly $2^w$, which turns its sign around. So

$$a < b \iff d < 0 \iff \text{SF} \ne \text{OF}$$

For unsigned numbers it is simpler: the difference is negative exactly if something had to be borrowed for the highest place, and that is `CF`.

## Explanation

The adder in the processor does not know whether its numbers have a sign. It gives the same result for both, and computes both kinds of overflow beside it, since that costs hardly anything. Which of the two matters is decided by the next instruction, and so by the types in the C program: `jl` for `int`, `jb` for `unsigned`.

Reading machine code, one can go the other way. A `ja` after a `cmp` says that an address, a size or another unsigned number was compared.

There is a trick in the names. *Above* and *below* are for unsigned numbers, *greater* and *less* for signed ones.

A `cmp` is a `sub` that forgets its result, and `test` is an `and` that does so. `test %rax, %rax` before `je` asks whether a register is 0, because `x & x` is `x`. In the syntax that `gcc` prints, `cmp b, a` has its operands the other way round than one says it: it computes $a - b$.

`inc` and `dec` leave `CF` as it was. The interpreter of the [next problem](sys-x86-loop) has to know that.

## Afterwards

<details>
<summary>Which flags does the jump jl read, and why is the sign not enough?</summary>

`SF` and `OF`: it is taken if they differ. If the difference does not fit, its sign is the wrong way round, and `OF` says so.

</details>

<details>
<summary>What is the difference between jl and jb?</summary>

`jl` compares signed numbers and reads `SF` and `OF`. `jb` compares unsigned numbers and reads `CF`. The `cmp` before them is the same.

</details>

<details>
<summary>What does test %rax, %rax followed by je do?</summary>

It jumps if the register is 0. `test` computes the bitwise and of its operands and keeps only the flags.

</details>
