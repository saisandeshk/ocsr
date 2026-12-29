---
name: hwsec-constant-time
title: The same steps, whatever the secret (constant time)
tags: [security, side channels, bits]
difficulty: Intermediate
---

## Statement

A program compares a secret of 8 bytes with a guess, byte by byte, and stops at the first that differs. The answer is only "no", but it comes a little later when the first byte was right. So one can find the first byte by trying 256 values, then the second, and so on: at most $8 \cdot 256 = 2048$ guesses, where there should be $2^{64}$. Every `if` over a secret, and every place in memory that depends on one, can be seen from outside in this way.

The remedy is code that takes the same steps for all secrets. You write four small parts of which such code is made.

Secrets are objects of the class `Secret`, which is given. It holds a number of 32 bits. You can compute with it using `+ - * & | ^ ~`, and with `<<` and `>>` by a plain number. Everything is modulo $2^{32}$, as with `uint32_t` in C, so `0 - Secret(1)` is $2^{32} - 1$. The other side may be a `Secret` or a plain `int`, and the result is a `Secret`. If you use one in an `if`, compare it, or take it as an index, it raises `Leak`.

- `is_zero(x)` returns a `Secret`: 1 if `x` is 0, otherwise 0. `x` can be any 32-bit number.
- `choose(bit, a, b)` returns `a` if the secret `bit` is 1, and `b` if it is 0.
- `same(a, b)` compares two lists of secret bytes with the same length. It returns a `Secret`: 1 if all are equal, otherwise 0.
- `look_up(table, index)` returns the entry of `table` at a secret index, as a `Secret`.

### Example

`reveal()` shows what is in a secret, and `Secret.trace` is a list of all operations so far.

```python
def steps(function, *args):
    Secret.trace.clear()
    result = function(*args)
    return len(Secret.trace), result.reveal()

key = [Secret(b) for b in b"swordfish"]
for guess in (b"aaaaaaaaa", b"swordaaaa", b"swordfish"):
    print(steps(same, key, [Secret(b) for b in guess])[1], end=" ")
print()
table = [10, 20, 30, 40]
print([steps(look_up, table, Secret(i))[1] for i in range(4)])
print(len({steps(look_up, table, Secret(i))[0] for i in range(4)}))
try:
    print(table[Secret(2)])
except Leak as leak:
    print("Leak:", leak)
```

```text output
0 0 1 
[10, 20, 30, 40]
1
Leak: a secret would decide what happens next
```

The number in the third line says that all four look-ups took the same number of steps.

### Rules

- The trace of operations is the same for all values of the secrets. It may depend on lengths, which are public.
- `reveal()` is for looking at results from outside. Your functions do not use it.
- `bit` in `choose` is always 0 or 1. `a` and `b` are secrets or plain numbers from 0 to $2^{32} - 1$, and so are the entries of the table.
- The table has at least one entry, and the index is always inside of it. For two empty lists, `same` returns 1.
- The result is always a `Secret`.

### Hints

<details>
<summary>Hint 1: a mask from a bit</summary>

`0 - bit` is 0 for the bit 0. What is it for the bit 1, written with 32 binary digits? And what does `mask & x` give in the two cases?

</details>

<details>
<summary>Hint 2: how zero differs from all others</summary>

For every number but 0, at least one of `x` and `0 - x` has its highest bit set. Try it with 1, with $2^{31}$ and with $2^{32} - 1$.

</details>

<details>
<summary>Hint 3: an index that nobody sees</summary>

If only one entry is read, the place tells which. So read all of them, and keep the right one. Which of your other functions says whether `i` is the right index?

</details>

## Theory

### From a number to one bit

Take $x$ between 1 and $2^{32} - 1$. Modulo $2^{32}$, `0 - x` is $2^{32} - x$. If $x < 2^{31}$, this is more than $2^{31}$ and has the highest bit. Otherwise $x$ has it itself. So `x | (0 - x)` has the highest bit for each $x$ but 0, and shifted by 31 places, that is 1 or 0.

`(x - 1) >> 31` is shorter, and wrong: for 0 it gives 1, but also for each $x$ above $2^{31}$. It is right for bytes, and that is how it gets into programs and goes wrong later.

### From one bit to a choice

`0 - bit` is a word full of zeros or full of ones. `a ^ b` is what one has to change in `b` to make it `a`. The mask lets this change through or not.

## Explanation

`same` collects all differences with `|` and asks once at the end. It must not stop, and it must not count how many bytes were equal either and then decide with an `if`.

`look_up` costs the whole table for each access. For the table of 256 entries that a well-known way to compute AES uses, this is far too slow. So good code for AES has no tables: it computes, or uses the instruction that processors have for it. [How much such a table gives away](hwsec-cache-partition) can be computed.

In Python itself nothing takes constant time. Large numbers take longer than small ones, and the class here only makes the *steps* visible. For real comparisons, use `hmac.compare_digest`. In C, the danger is the compiler. It may see through the mask and make a jump out of it, since that has the same result. Libraries for cryptography therefore look at the machine code, or write these parts in assembly.

And even the same instructions are not always the same time. On many processors, a division takes longer for large numbers. In 2023, one division by a constant in several programs for the new method Kyber was found to give away its key. There is no `/` in this class for that reason.

## Afterwards

<details>
<summary>What must not depend on a secret, if a program is to run in constant time?</summary>

Which way it goes (`if`, the end of a loop), which places of memory it touches, and the operands of instructions whose time varies, such as division.

</details>

<details>
<summary>How do you choose between two values without an `if`?</summary>

Make a mask of all ones or all zeros from the bit, and take `b ^ (mask & (a ^ b))`.

</details>

<details>
<summary>Why is it a problem if a comparison of passwords or signatures stops at the first difference?</summary>

The time says how many of the first bytes were right. So one can find them one after the other, with 256 tries for each.

</details>
