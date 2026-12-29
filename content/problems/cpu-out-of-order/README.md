---
name: cpu-out-of-order
title: A processor that does not wait (out-of-order execution)
tags: [processors, scheduling, performance]
difficulty: Mastery
---

## Statement

A number that has to come from the main memory takes 200 to 300 cycles. A processor that did its instructions one after the other would do nothing during that time. A modern one looks ahead. It takes up instructions in their order, starts each as soon as its inputs are there, whatever the order, and lets them leave in the original order again, so that nobody notices.

An instruction is a tuple `(kind, target, reads)`: what it does, the register that it writes, and the tuple of the registers that it reads. `latency` is a dictionary from kinds to numbers of cycles.

Write three functions.

- `producers(program)` returns for each instruction a tuple, parallel to its `reads`: the number of the instruction that has written this register last before it, or `None` if there is none. An instruction depends on these and on nothing else.
- `limit(program, latency)` returns how many cycles the program takes if the processor can do any number of things at once: the longest chain of instructions that wait for each other.
- `simulate(program, latency, window, width)` returns for each instruction a tuple `(enter, start, done, leave)` of cycles.

The processor has a *window* with room for `window` instructions. In each cycle, the first one is cycle 1, three things happen, in this order:

1. **Leave.** Up to `width` instructions leave the window, in the order of the program. One can leave if it was done in an earlier cycle and all before it have left, in this cycle at the latest.
2. **Start.** Up to `width` instructions start, the oldest first. One can start if it entered in an earlier cycle and all its producers were done in an earlier cycle. With a latency of $c$, an instruction that starts in cycle $s$ is done in cycle $s + c - 1$.
3. **Enter.** Up to `width` instructions enter, in the order of the program, as long as there is room. The places of those that left in this cycle are free already.

### Example

One round of a loop loads a number, computes with it in two steps, and moves on to the next address. All rounds use the same four registers. Every tenth load misses the cache.

```python
def loop(rounds):
    program = []
    for i in range(rounds):
        program += [
            ("miss" if i % 10 == 0 else "load", "x", ("address",)),
            ("multiply", "y", ("x", "x")),
            ("add", "sum", ("sum", "y")),
            ("add", "address", ("address",)),
        ]
    return program

latency = {"load": 4, "miss": 300, "multiply": 4, "add": 1}
program = loop(500)
print(producers(loop(2)))
print("limit", limit(program, latency))
for window in (1, 16, 64, 256, 1024):
    print(window, simulate(program, latency, window, width=4)[-1][3])
```

```text output
[(None,), (0, 0), (None, 1), (None,), (3,), (4, 4), (2, 5), (3,)]
limit 804
1 21801
16 15905
64 7766
256 2506
1024 862
```

### Rules

- `program` can be empty: then the results are `[]`, `0` and `[]`. If an instruction reads the same register twice, its number appears twice in the tuple.
- `limit` counts only the cycles in which something of the chain is computed, without entering and leaving.
- All latencies are at least 1, and so are `window` and `width`.
- A program with 2,000 instructions must not take more than a few seconds, also if one instruction takes thousands of cycles.

### Hints

<details>
<summary>Hint 1: from registers to instructions</summary>

Go through the program once and keep a dictionary from each register to the number of the instruction that wrote it last. In which order do you read and update it, if an instruction reads and writes the same register?

</details>

<details>
<summary>Hint 2: what has to be kept from cycle to cycle</summary>

The window is always a piece of the program without gaps: from the oldest one that has not left to the last one that has entered. Two numbers describe it. For each instruction in it, you need to know whether it has started, and when it is done.

</details>

<details>
<summary>Hint 3: a check without the simulation</summary>

If `width` and `window` are larger than the program, every instruction enters in cycle 1, starts one cycle after its last producer is done, and leaves one cycle after it is done, or together with the one before it. The last `done` is `limit` plus 1.

</details>

## Theory

### Registers are names, not places

In the example, each round writes `x`. If `x` were one place, round 2 could not load its number before round 1 has multiplied with the old one. But round 2 does not need anything of round 1's `x`. The two only share a name. So the processor gives each write a new place of its own, and each read refers to the instruction that wrote last. This is *register renaming*, and `producers` does exactly that. What is left are the true dependencies, where a value flows from one instruction to the other.

### The window is what counts

While one load waits for 300 cycles, the instructions behind it go on, and they cannot leave, because they have to leave in order. With 4 instructions per cycle, a window of 64 is full after 16 cycles. Then the processor stands still, however fast it is. If the window has room for $w$ instructions, only misses that lie less than $w$ instructions apart can overlap.

## Explanation

Why do they have to leave in order at all? If an instruction fails, for instance a division by zero or a page that is missing, the system has to see a machine in which everything before it is done and nothing behind it. As long as an instruction is in the window, its result is only preliminary and can be thrown away. The same mechanism removes everything behind a jump that was guessed wrongly.

The idea was built first for the IBM 360/91 in 1967, by Robert Tomasulo. That machine did not let the instructions leave in order. The window, called *reorder buffer*, came in the 1980s. In 2020, Apple's M1 was measured at more than 600 entries, when processors for servers had 200 to 350.

Look at the numbers in the example. From a window of 16 to one of 1,024 the program gets faster by a factor of 18, without a faster clock and without faster arithmetic. It cannot get much better than that. The limit is one miss and one multiplication, followed by a chain of 500 additions, each of which needs the sum before it. To shorten this chain, the program has to change, for example with several sums.

This model leaves out that real processors have only a few units for each kind of work, that jumps are guessed, and that loads may only overtake stores if the addresses differ.

## Afterwards

<details>
<summary>What does register renaming remove?</summary>

The dependencies that exist only because two instructions use the same register name. What stays are those where a value is really passed on.

</details>

<details>
<summary>Why do instructions leave in the order of the program?</summary>

So that an error or a wrongly guessed jump can be handled as if everything before had happened and nothing after it.

</details>

<details>
<summary>What limits a processor during a cache miss?</summary>

The size of its window. The missing load cannot leave, so the window fills up behind it, and then nothing new can start.

</details>
