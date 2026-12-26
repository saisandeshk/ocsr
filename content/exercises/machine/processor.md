# Run what the compiler made

**Platform** — Linux · C17 on x86-64

## Description

A compiled function is a row of bytes, and a processor is whoever carries them out. Write one yourself, in C. `processor.c` holds four small functions as gcc has made them. Your `run` goes through their bytes: it fetches an instruction, finds out what it means, does it, and takes the next one, until it comes to a `ret`.

Two instructions work already: the `mov` that puts a number into a register, and `ret`. That is enough for the first function. The others need these:

| Bytes        | Name                  | What it does                                                         |
| ------------ | --------------------- | -------------------------------------------------------------------- |
| `48 89 m`    | `mov`                 | copies the middle register into the last one                         |
| `48 01 m`    | `add`                 | adds the middle register to the last one                             |
| `48 29 m`    | `sub`                 | takes the middle register away from the last one                     |
| `48 39 m`    | `cmp`                 | like `sub`, but keeps nothing except the flags                       |
| `48 85 m`    | `test`                | works out `last & middle` and keeps nothing except the flags         |
| `48 0f af m` | `imul`                | multiplies the middle register by the last one: here it is the other way round |
| `48 83 m n` | `add`, `sub` or `cmp` | the same with the number `n` in the place of the middle register. The middle says which: 0, 5 or 7 |
| `eb d`       | `jmp`                 | goes on `d` bytes further                                            |
| `74 d`       | `je`                  | the same, if the two numbers were equal                              |
| `75 d`       | `jne`                 | if they were not equal                                               |
| `7c d`       | `jl`                  | if the first was less                                                |
| `7d d`       | `jge`                 | if it was greater or equal                                           |
| `7e d`       | `jle`                 | if it was less or equal                                              |
| `7f d`       | `jg`                  | if it was greater                                                    |

The byte `m` names two registers. Written in bits, `f7` is `11 110 111`: the `11` says that both are registers, the middle three bits are the number of one, here 6, and the last three that of the other, here 7. The numbers stand in the program, from `RAX` to `RDI`. The bytes `n` and `d` are numbers from -128 to 127.

`cmp %rsi,%rdi` is `48 39 f7`. Its first number is the one in `rdi`, the last register, and `jl` asks whether that one was less.

## Example

Each function runs twice: on your processor, and on the real one.

```console
$ gcc -o processor processor.c
$ ./processor
answer()
      42  says your processor
      42  says the real one
larger(3, 8)
       8  says your processor
       8  says the real one
```

**Try first** — Take `larger` in the program and do its work with a pencil, for 3 and 8. Which byte is read after `7c 04`, when the jump is taken? Count from the instruction behind it. Then take `48 01 f0` apart into bits and say what it adds to what, before you look it up.

**Go on** — Give it a function of yours that works with `long` and loops. `gcc -Og -fcf-protection=none -c mine.c` and `objdump -d mine.o` show its bytes. Which one does your processor not know? Teach it. With `push`, `pop` and `call` a function can even call itself, but for that your processor needs a memory for its stack.

## Concepts to learn

1. **Fetch, decode, execute** <!-- use fetch-decode-execute -->

   That is all a processor does, over and over. The program counter always points to the byte that is read next. So while an instruction is carried out, it stands already at the one behind it. Whoever knows that knows from where a jump counts.\
   **Book** — _Computer Systems: A Programmer's Perspective_ · §4.3.1

   <details><summary>Review questions</summary>
   <details><summary>A jump <code>eb 05</code> stands at byte 10. Where does it go?</summary>To 17: the next instruction begins at 12, and 5 more are 17.</details>
   <details><summary>What does <code>eb fe</code> do?</summary>It jumps to itself, for ever: <code>fe</code> is -2, and the jump is two bytes long.</details>
   <details><summary>How does the processor know where an instruction ends?</summary>From its first bytes. They say how many more belong to it.</details>
   </details>

2. **Bits in a byte are fields** <!-- use instruction-encoding-fields -->

   Three bits are enough for the number of one out of eight registers, so one byte has room for two of them, and two bits are left to say how the last one is meant. In C you get at a field by moving it to the right end and cutting off the rest: `m >> 3 & 7` is the middle one.\
   **Book** — _The C Programming Language_ · §2.9, p. 48

   <details><summary>Review questions</summary>
   <details><summary>What are the three fields of <code>c7</code>?</summary>11, 000 and 111: two registers, 0 in the middle and 7 at the end, which are rax and rdi.</details>
   <details><summary>Which bits does <code>m & 7</code> keep?</summary>The last three.</details>
   </details>

3. **A byte has a sign only if you say so** <!-- use sign-extension -->

   The byte `ff` is 255 or -1, and nothing in it says which. The type decides: a `uint8_t` is never negative, an `int8_t` with these bits is -1. When it becomes a larger number, the first gets zeros in front and the second copies of its sign.\
   **Book** — _The C Programming Language_ · §2.7, p. 42

   <details><summary>Review questions</summary>
   <details><summary>Why does a loop never come back when its jump reads <code>f2</code> as 242?</summary>It goes 242 bytes forwards instead of 14 back, and lands behind the function.</details>
   <details><summary>What is <code>(int64_t)(int8_t)0x80</code>?</summary>-128.</details>
   </details>

4. **The flags remember the last comparison** <!-- use condition-flags-and-signed-overflow -->

   `cmp` and the jump behind it are two instructions, so something has to be kept in between: whether the difference was zero, whether it was negative, and whether it did not fit into 64 bits. The third one matters. The smallest number minus 1 does not fit, and what comes out looks positive. So "less" means that sign and overflow differ. `__builtin_sub_overflow(a, b, &d)` puts the difference of two `int64_t` into `d` and says whether it did not fit.\
   **Also** — [Jcc, all jumps with their conditions](https://www.felixcloutier.com/x86/jcc)

   <details><summary>Review questions</summary>
   <details><summary>Which flags say that the first number was less or equal?</summary>Zero is set, or sign and overflow differ.</details>
   <details><summary>Why does gcc write <code>test %rdi,%rdi</code>?</summary>It wants to compare rdi with zero. A number and itself give that number, and the flags say whether it is zero or negative.</details>
   <p><strong>Common misconception</strong> “A negative difference means that the first number was less.” That is true only while the difference fits.</p>
   </details>

5. **Bytes are data until somebody runs them** <!-- use data-code-and-page-protection -->

   The function `really` copies the same bytes into fresh memory, asks the kernel to let the processor run what lies there, and calls it. It needs to ask: a program may write to its data but not run it, and run its code but not write to it. That keeps people from sending a program some bytes and making it run them.\
   **Also** — [mprotect(2)](https://man7.org/linux/man-pages/man2/mprotect.2.html)

   <details><summary>Review questions</summary>
   <details><summary>What happens without the call to <code>mprotect</code>?</summary>The program is ended with a segmentation fault as soon as the processor fetches the first byte.</details>
   </details>
