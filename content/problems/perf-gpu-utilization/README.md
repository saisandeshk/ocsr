---
name: perf-gpu-utilization
title: One register more, and a block less fits (occupancy)
tags: [performance, gpu]
difficulty: Intermediate
---

## Statement

A processor of a GPU waits hundreds of cycles when it asks the large memory for something. It hides that by having many threads there at once: while some of them wait, it works for others, and changes between them without losing any time. So it helps to have as many threads on the processor as possible. How many of them fit is called the *occupancy*.

Threads come in blocks, and a block starts only if all that it needs is free on one processor. All blocks there share four things:

| in `chip` | what is shared |
| --- | --- |
| `"blocks"` | how many blocks the processor can look after |
| `"threads"` | how many threads |
| `"registers"` | registers, the fastest memory, for all threads together |
| `"shared"` | bytes of shared memory, for all blocks together |

A kernel is described by the threads of a block, the registers that each *thread* needs, and the bytes of shared memory that each *block* needs. Write two functions.

- `blocks_at_once(chip, threads, registers, shared)` returns how many blocks are on one processor at the same time.
- `registers_left(chip, threads, registers, shared)` returns the largest number of registers that each thread could use without a block less being there. That is the number to know when one makes a kernel faster by keeping more in registers.

### Example

Blocks of 256 threads on a processor of an H100. With 32 registers for each thread, it is full. The 33rd register costs a whole block. The last line has a kernel that needs shared memory as well.

```python
for registers in (16, 32, 33, 64, 65):
    n = blocks_at_once(H100, 256, registers, 0)
    print(registers, n, "blocks", f"{n * 256 / H100['threads']:.0%}",
          registers_left(H100, 256, registers, 0))
print(blocks_at_once(H100, 256, 32, 40_000), registers_left(H100, 256, 32, 40_000))
```

```text output
16 8 blocks 100% 32
32 8 blocks 100% 32
33 7 blocks 88% 36
64 4 blocks 50% 64
65 3 blocks 38% 85
5 51
```

### Rules

- `registers` and `shared` can be 0. Then they limit nothing.
- At least one block fits.
- All numbers are whole.

### Hints

<details>
<summary>Hint 1: four limits</summary>

For each of the four, ask how many blocks fit if it were the only one. What is the answer if all four hold at the same time?

</details>

<details>
<summary>Hint 2: the other way around</summary>

You know how many blocks run. If exactly that many divide the registers of the processor among all of their threads, how many does each thread get?

</details>

## Theory

### Stairs

The number of blocks is a whole number, so it falls in steps. Between two steps, more registers cost nothing. On the edge of one, a single register more takes a whole block away, with all its threads. For the numbers above, the edges lie at 32, 36, 42, 51, 64, 85, 128: the total of 65,536, divided by 256 threads and by 8, 7, 6, … blocks.

### Is full always better?

No. More threads help only as long as the processor would otherwise have to wait. A kernel that calculates in registers most of the time runs at full speed with a quarter of the threads. If it reads from the large memory all the time, then with full occupancy it is the bandwidth of the memory that everybody waits for. In between, occupancy decides. So a kernel for matrix products gladly gives up threads for more registers, and one that adds two arrays does not need many registers in the first place.

## Explanation

`registers_left` turns the third limit around. It has to begin with the number of blocks that *really* run: if the shared memory is what limits them, as in the last line of the example, there are registers to spare.

Real chips give out registers in steps of eight for each thread, and no thread can have more than 255 of them. The compiler decides how many a kernel needs, and NVIDIA's profiler shows the occupancy and what limits it. If the registers do not suffice at all, the compiler puts values into the large memory in between (*spilling*), which costs far more than a lost block.

What tools such as `nvidia-smi` call *utilization* is something else: the share of the time in which [any kernel at all](perf-gpu-utilization-tracker) was running.

## Afterwards

<details>
<summary>Why does a GPU want more threads on a processor than it can compute with at once?</summary>

Reading from the large memory takes hundreds of cycles. While some threads wait, the processor works for others.

</details>

<details>
<summary>What limits how many blocks run on one processor at the same time?</summary>

Four things that all blocks share: the number of blocks and of threads that it can look after, its registers, and its shared memory. The scarcest one decides.

</details>
