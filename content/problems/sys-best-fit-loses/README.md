---
name: sys-best-fit-loses
title: First fit or best fit? Find a program that decides
tags: [memory allocation, fragmentation, search]
difficulty: Intermediate
---

## Statement

A heap has 100 bytes free, a program asks for 40, and `malloc` says no: the free bytes lie in small holes. How much gets lost like this depends on where the allocator puts each block. *First fit* takes the first hole that is large enough. *Best fit* takes the smallest one, so that large holes stay whole. That sounds better, and for some programs it is. You write both, and then a search that finds the shortest program on which one of them fails and the other does not.

Write the class `Heap(size, policy)` for a heap with the addresses 0 to `size - 1`:

- `malloc(n)` returns the address of a free block of `n` bytes, at the beginning of the hole that the policy chooses, or `None` if no hole is large enough.
- `free(address)` gives the block back. If there are holes directly before or behind it, they become one hole.
- `holes()` returns all holes as a list of `(address, length)`, sorted by address.

A *program* is a list of numbers. A positive number `n` is `malloc(n)`. A number `-k` frees the block of the `k`-th `malloc` of this program, counted from 1. Write the function `decide(size, sizes, winner, loser)`. It returns the shortest program that runs on a heap with the policy `winner`, while on a heap with the policy `loser` the last `malloc` returns `None`. It uses only requests for the sizes in `sizes`.

### Example

First a heap with two holes, of 3 and of 2 bytes. Then the shortest programs, on a heap with 6 bytes, for which one policy is enough and the other is not.

```python
for policy in ("first", "best"):
    heap = Heap(9, policy)
    a, b, c, d = heap.malloc(3), heap.malloc(1), heap.malloc(2), heap.malloc(3)
    heap.free(a)
    heap.free(c)
    print(policy, heap.holes(), "2 bytes at", heap.malloc(2), heap.holes())
print(decide(6, [1, 2, 3], winner="best", loser="first"))
print(decide(6, [1, 2, 3], winner="first", loser="best"))
```

```text output
first [(0, 3), (4, 2)] 2 bytes at 0 [(2, 1), (4, 2)]
best [(0, 3), (4, 2)] 2 bytes at 4 [(0, 3)]
[2, 3, -1, 1, 2]
[3, 1, -1, 1, 2, 2]
```

### Rules

- `policy` is `"first"`, `"best"` or `"worst"`. The first one takes the hole with the lowest address of all that are large enough, the second one the smallest, and the third one the largest. Among holes of the same length the lowest address counts.
- `n` is at least 1. A hole of which nothing is left disappears. `free` gets only addresses that `malloc` has returned and that were not freed since.
- There are no headers: each byte of the heap can be given out. At the beginning there is one hole, and none if `size` is 0.
- In a program each block is freed at most once, and only after its `malloc`. All `malloc` calls work with the policy `winner`, and with the policy `loser` all but the last one.
- Of several shortest programs, take the first one in this order: at the first place where two programs differ, a request comes before a `free`, requests come in the order of `sizes`, and of two `free` the one with the smaller `k` comes first.
- If there is no such program, the result is `None`.

### Hints

<details>
<summary>Hint 1: holes that touch each other</summary>

Keep the holes in a sorted list. After you have put a new one in, compare its end with the start of the next one, and the end of the one before with its start. How many holes can become one?

</details>

<details>
<summary>Hint 2: what is a point of the search?</summary>

Two heaps go through the same program. What matters for the future is which blocks are in use, and where each of them lies in both heaps. The way there does not matter. This is a breadth-first search, and points that were seen before are left out.

</details>

<details>
<summary>Hint 3: a heap that can be copied</summary>

In the search you go on from the same point in several directions. It is enough to store the program that leads to a point, and to run it again on two new heaps.

</details>

## Explanation

Both policies lose, each to the other one. That is no accident of small heaps: for each policy that has to answer at once, without knowing the future, there is a program that ruins it. Measured on real programs, first fit and best fit waste about the same, and worst fit clearly more. So allocators choose by speed, with lists of holes for each size, which come close to best fit without a search.

Why does best fit lose here? It fills the smallest hole and leaves an even smaller rest, which is of use to nobody. First fit cuts from the large hole and keeps the medium one, which is what the next request needs.

The order of the program is what matters, and the search shows it: the same blocks, freed in another order, fit without a problem.

In the search, two programs lead to the same point if the same blocks lie at the same places in both heaps. The numbers of the blocks do not have to agree, and this is why the solution stores the places as a set. The state of the holes follows from the blocks, so it need not be stored.

A real heap has a header in front of each block and rounds all sizes, mostly to a multiple of 16. These bytes are lost *inside* the blocks, while the holes are lost *between* them. A small request can lose more to the first than to the second.

## Afterwards

<details>
<summary>What is external fragmentation?</summary>

There is enough free memory in total, but no single hole is large enough for the request, because the free bytes lie between blocks that are in use.

</details>

<details>
<summary>Why is best fit not always best?</summary>

It leaves the smallest rests, and these are often too small for any request. Another choice would have kept a hole that a later request needs.

</details>

<details>
<summary>Why does an allocator merge neighboring holes?</summary>

Two holes side by side are one larger one. Without merging, a request can fail although the free bytes lie next to each other.

</details>
