---
name: sys-conservative-gc
title: A number that looks like a pointer (mark and sweep for C)
tags: [memory allocation, garbage collection, graphs]
difficulty: Intermediate
---

## Statement

A garbage collector frees the blocks that the program can no longer reach. In Python it knows which values are pointers. In C it does not: a word of memory is a pointer or a number, and nobody wrote down which. So a collector for C is careful. Every word that could be a pointer into a block is treated as one. That is safe, and now and then an innocent number keeps a lot of garbage alive.

The memory is a list of words, and an address is an index into it. `blocks` is a dictionary from the first address of each block that is in use to its length in words. The *roots* are the words in registers, on the stack and in global variables.

Write two functions.

- `mark(memory, blocks, roots)` returns the set of the blocks, by their first address, that can be reached: a word among the roots points into them, or a word inside a block that can be reached does.
- `collect(memory, blocks, roots)` removes all other blocks from `blocks`, and returns how many words were freed.

A word points into a block if it is the address of any of its words, the first one or a later one.

### Example

A list of 1,000 nodes, each with a value and the address of the next node, and a ring of two nodes. The program has forgotten both. But one of its variables holds the price 1996, in cents.

```python
memory, blocks = [0] * 4000, {}
for i in range(1000):
    blocks[1000 + 2 * i] = 2
    memory[1001 + 2 * i] = 1002 + 2 * i if i < 999 else 0
blocks |= {3500: 2, 3600: 2}
memory[3501], memory[3601] = 3600, 3500

for roots in ([7, 1996], [7]):
    freed = collect(memory, blocks, roots)
    print(freed, "words freed,", len(blocks), "blocks left")
```

```text output
1000 words freed, 502 blocks left
1004 words freed, 0 blocks left
```

The ring is freed, although each of its nodes is still pointed to by the other one. Half of the list stays because of the price.

### Rules

- Blocks do not overlap, but there can be words between them that belong to no block. Each block has at least one word.
- Words can be any integers, also negative ones and ones larger than the memory. A word that lies in no block is no pointer.
- The words in a block count, all of them. The words outside of all blocks do not, unless they are among the roots.
- `mark` changes nothing. `collect` changes `blocks` and not `memory`.
- There can be 100,000 blocks, and they can hang on each other in one long list. The time must not grow with the number of blocks for each word.

### Hints

<details>
<summary>Hint 1: which block does an address belong to?</summary>

If the first addresses are sorted, only one block comes into question: the last one that begins at or before the address. How do you find it without going through all of them, and what do you still have to check?

</details>

<details>
<summary>Hint 2: a graph and a list of work</summary>

Blocks are the points of a graph, and words are its edges. A function that calls itself for each edge ends with an error at a long list. Keep a list of blocks whose words you still have to look at.

</details>

## Explanation

The collector does not ask what is garbage. It asks what can be reached, and the rest is garbage. This is why the ring disappears: counting how many pointers lead to a block, as Python does in the first place, would never free it. Python has a second collector for exactly these rings.

Being careful has a price in both directions. A number that looks like an address keeps a block alive, and with it everything behind it. That is a leak and no error. The other direction would be worse: freeing a block that is still used. This is also why the collector may not move blocks. It would have to change the pointers, and one of them may be a price.

On a machine with 64 bits, a random number hits the heap rarely, since the heap is a tiny part of all addresses. With 32 bits this was a real problem for programs with much data.

A pointer to the middle of a block has to count, because C programs walk through arrays with them, and the compiler does it too, even if the source does not. A program can still hide a pointer from the collector, for example by storing two pointers combined with an exclusive or.

The best-known collector of this kind is the one by Boehm, Demers and Weiser. It is linked to a C program in place of `malloc`, and `free` is no longer needed.

## Afterwards

<details>
<summary>Why does counting references not find all garbage?</summary>

Two blocks that point to each other keep their counts above 0, although no path from the program leads to them.

</details>

<details>
<summary>What does conservative mean for a garbage collector?</summary>

It treats every word that could be an address of a block as a pointer. So it may keep garbage, and it never frees a block that can be reached.

</details>

<details>
<summary>Why can such a collector not move blocks together?</summary>

It would have to change all pointers to a moved block, and it does not know which words are pointers and which are numbers.

</details>
