---
name: bin-stack-canary
title: A guard in front of the way back (stack canaries)
tags: [security, memory, compilers]
difficulty: Advanced
---

## Statement

When a function is called, the address to which it has to return is put on the stack, next to its own variables. In C, nobody checks whether something that is written into an array fits. If it is too long, it runs over the neighbors, and in the end over the address. The function then returns to wherever these bytes point. Compilers have a remedy that costs a few instructions: they put a secret number between the variables and the address, and look at it before the return. It is called a *canary*, after the birds that miners took along to warn them of gas.

You build a stack on which that can be watched. The memory is a `bytearray` of zeros, and the stack grows from its end down to 0. Numbers have 8 bytes, the least significant first.

- `Stack(size, canary=None)` is an empty stack. `canary` is 8 bytes, or `None` for a stack without protection.
- `call(return_to, variables)` makes a frame for a function. `variables` is a list of pairs `(name, size)`. From the highest free address down, this is put on the stack:
  1. the number `return_to`, in 8 bytes
  2. the canary, if there is one
  3. the variables, one below the other. Without a canary they come in the order of the list. With one, first all *arrays*, that is all variables of more than 8 bytes, in the order of the list, and below them all others, in the order of the list.

  It returns a dictionary with the address of each variable, that is of its lowest byte.
- `write(address, data)` puts bytes into the memory, upward from the address. It does not ask to whom the place belongs.
- `copy_text(address, text)` does the same as the function `strcpy` in C: it writes the bytes of `text` up to the first 0, and then a 0.
- `read(address, size)` returns so many bytes as `bytes`.
- `leave()` ends the function that was called last, and takes its frame from the stack. It returns the address to which the program goes on, as it stands in the memory now. If there is a canary and it has changed, it raises `Smashed`, which is given.

### Example

A function has an array for a name and a number that says whether somebody is an administrator. What happens if the name is longer than 16 bytes?

```python
for canary in (None, b"\x00\x8f\x1c\x55\xa2\x07\xe9\x3b"):
    for length in (15, 16, 24, 30):
        stack = Stack(256, canary)
        at = stack.call(0x401234, [("admin", 8), ("name", 16)])
        stack.copy_text(at["name"], b"A" * length)
        admin = int.from_bytes(stack.read(at["admin"], 8), "little")
        try:
            end = hex(stack.leave())
        except Smashed:
            end = "stopped"
        print(length, hex(admin), end)
```

```text output
15 0x0 0x401234
16 0x0 0x401234
24 0x4141414141414141 0x401200
30 0x4141414141414141 0x414141414141
15 0x0 0x401234
16 0x0 0x401234
24 0x0 stopped
30 0x0 stopped
```

Without protection, 16 letters are one byte too many, and nobody notices. With it, the number lies below the array and out of reach, and the change of the address is found before it is used.

### Rules

- The free part of the stack keeps what was written there. `call` writes only the address and the canary, and leaves the variables as they are.
- `write`, `copy_text` and `read` raise an `IndexError` if any of the bytes lies outside of the memory, and then nothing is written. `call` raises a `MemoryError` if the frame does not fit into the free part, and then nothing changes.
- The names within a frame are different. A name can occur in several frames.
- `leave` is only called if there is a frame. After a `Smashed`, the stack is not used any more.
- A text without a 0 is written completely.

### Hints

<details>
<summary>Hint 1: what one has to remember</summary>

One number says where the free part ends. A frame begins there and ends lower. To take a frame away, you have to know where it began. Keep a list for that.

</details>

<details>
<summary>Hint 2: the traps of a bytearray</summary>

`memory[250:260] = ten_bytes` on 256 bytes raises nothing, it makes the memory longer. And `memory[-3]` is a byte near the end. So check both ends before you write.

</details>

<details>
<summary>Hint 3: arrays first</summary>

`sorted` with a key that is `False` or `True` divides a list into two parts, and keeps the order inside each of them.

</details>

## Theory

### Why the guard stands where it stands

What is written into an array goes from low to high addresses, without a gap. To reach the return address from below, it has to run over all that lies between. So a changed address goes with a changed canary, unless the very same bytes were written there again. For that, one must know them. They are drawn at random when the program starts.

This is a statement about *writes without a gap*. If a mistake lets somebody write at a single place of their choice, they can jump over the guard, and it notices nothing.

### Why it begins with a 0

On Linux with 64 bits, the lowest byte of the canary is always 0, and only 7 bytes are random. This looks like a waste. But most of these mistakes happen with texts, and a function such as `strcpy` stops at the first 0. Whoever knows the canary and wants to write it as a part of a text needs a 0 in the middle, and there the text ends. It also helps the other way around: a text right below the canary that lost its own end is printed up to this 0, and the secret stays where it is.

### Why the arrays move up

The canary is only looked at when the function returns. Until then, it computes with its variables. If they lie above the array, they have been changed and used by then. So the compiler puts the arrays right below the canary, and everything else below the arrays. The overflow then reaches only other arrays and the guard.

## Explanation

The example shows the most unpleasant kind of mistake, with 16 letters. Only the 0 at the end of the text does not fit. Without protection it goes into the lowest byte of `admin`. Here this byte was 0 already, and nothing has happened, as far as anybody can see. With the canary, it lands on the one byte of it that is 0 as well. Both remain silent, so a canary does not tell whether a program is correct. For that, there is AddressSanitizer, which has a guard around *every* variable and looks at each access.

An address that comes out of `leave` is no more than a number here. On a real machine it would be the next instruction. This is why the check has to come before the return, and why the program ends at once. It is not worth trying to go on: nobody knows what else has been written over.

In gcc and clang, the option is `-fstack-protector-strong`, and most distributions of Linux use it for everything. It adds the guard only to functions with arrays, or where the address of a variable is passed on. If a program says `*** stack smashing detected ***`, it was this check.

A canary limits the damage. The mistake is that nobody compared the lengths, and it is repaired there. Languages that check each access, such as Python, Go or Rust, do not have it. Other protections are visible in [the file of the program](bin-elf-protections).

## Afterwards

<details>
<summary>What is a stack canary, and when is it checked?</summary>

A secret number between the variables of a function and its return address. It is compared before the function returns. If it has changed, something was written over the end of an array, and the program is stopped.

</details>

<details>
<summary>What does a canary not notice?</summary>

Changes that do not touch it: of variables between the array and the canary, writes at a single place behind it, and everything outside of the stack.

</details>

<details>
<summary>Why is one of its bytes always 0?</summary>

A copied text ends at the first 0. So the canary cannot be written again as a part of a text, even by somebody who knows it.

</details>
