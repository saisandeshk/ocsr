# Keep a core busy

**Platform** — Linux · C17 on x86-64 with AVX2

## Description

Most of the work of a model is multiplying matrices. In `gemm.c` there is a product that everybody would write: three loops, in the order that is kindest to memory. It has the compiler's full help, and still one core could do five times as much. Write the kernel that gets it there.

The trick is a tile. Take 6 rows and 16 columns of the result, which are 96 numbers, and finish them before you touch any others. 96 floats fit into twelve vector registers, so while thousands of products are added to them, nothing is written to memory at all.

There are three functions, and you write them in this order:

1. `pack` copies 16 columns of `b` into a strip where they lie side by side.
2. `kernel` multiplies 6 rows of `a` by a strip and adds the result to one tile of `c`. The one in the file is right, and slow. Look for what it does again and again in memory.
3. `gemm` goes over the whole matrix, strip after strip and tile after tile, and takes care of what is left over at the edges.

No vector instruction has to be written by hand. If the loops are plain and the tile is an array of your own, gcc finds them.

## Example

These are billions of additions and multiplications in a second, on one core. Before you begin, both columns are the same:

```console
$ gcc -o gemm gemm.c
$ ./gemm
  size     three loops           yours
    96       32 GFLOP/s      113 GFLOP/s
   480       25 GFLOP/s      134 GFLOP/s
  1000       25 GFLOP/s      102 GFLOP/s
  1024       24 GFLOP/s      105 GFLOP/s
```

**Try first** — Work out what one core could do at most. It begins two vector instructions in every cycle, each of them multiplies and adds eight floats, and it has about five billion cycles in a second. What share of that do the three loops reach in the table? Then say how often `kernel` reads and writes the same number of `c` when `k` is 1000.

**Go on** — There are more cores. Give each of eight threads its own strips, with `pthread_create`, and a strip of memory of its own to pack into. Why can no two of them ever write to the same place? Then try a size of 2048 and pack `a` as well, in blocks of 96 rows and 256 columns: what does that change, and for whom?

## Concepts to learn

1. **A tile of the result stays in registers** <!-- use register-blocking -->

   An addition into memory is a load, an addition and a store. An addition into a register is one instruction. A core has 16 vector registers with room for eight floats each. Twelve of them hold a tile of 6 by 16, two hold a row of the strip, and one holds the number of `a` that both are multiplied by. That makes fifteen, and a larger tile would not fit any more.\
   **Also** — [Algorithmica · Matrix multiplication](https://en.algorithmica.org/hpc/algorithms/matmul/)

   <details><summary>Review questions</summary>
   <details><summary>Why can the compiler not keep the numbers of <code>c</code> in registers by itself?</summary><code>c</code>, <code>a</code> and <code>strip</code> are all pointers to floats. For all it knows, a write to <code>c</code> changes what is read from <code>a</code> next, so it has to be done at once. Nobody else has a pointer to an array of your own.</details>
   <details><summary>How many numbers of <code>a</code> and of the strip are loaded for the 96 products of one step?</summary>6 and 16. Each number of <code>a</code> is used 16 times, and each number of the strip 6 times.</details>
   </details>

2. **Two are begun in every cycle, and four cycles later they are done** <!-- use latency-and-throughput -->

   A multiply-and-add takes four cycles, but the core can begin two new ones in each cycle, as long as none waits for another. So at least eight sums must be on their way at the same time to keep it busy. The tile has twelve registers and each is a sum of its own.\
   **Book** — _Computer Systems: A Programmer's Perspective_ · §5.7–5.9

   <details><summary>Review questions</summary>
   <details><summary>How fast would a tile of 1 by 16 be?</summary>It has two registers, so two additions are on their way, and each takes four cycles. That is one in two cycles, a quarter of what the core can do.</details>
   <p><strong>Common misconception</strong> “More vector registers in use means more speed.” Beyond eight sums it is no longer the additions that wait. A larger tile helps because fewer numbers are loaded for each product.</p>
   </details>

3. **What is read in a row should lie in a row** <!-- use packing -->

   The next row of a strip lies `n` floats further on in `b`, so nearly every step touches a new line of 64 bytes and uses a part of it. A packed strip is read from its beginning to its end, and it is used again for every six rows of `a`. The copy costs one read and one write for each number, and the work that follows uses it hundreds of times.\
   **Book** — _Computer Systems: A Programmer's Perspective_ · §6.6.2

   <details><summary>Review questions</summary>
   <details><summary>Why is the size 1024 so bad for a product that does not pack?</summary>A row is 4096 bytes long. The place of a line in the first cache is given by the last 12 bits of its address, so all rows of a strip want the same few places, and throw each other out.</details>
   <details><summary>When would packing not be worth it?</summary>When the strip is used only a few times, which means that <code>a</code> has few rows.</details>
   </details>
