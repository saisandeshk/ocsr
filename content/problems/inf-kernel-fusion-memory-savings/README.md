---
name: inf-kernel-fusion-memory-savings
title: What a fused kernel does not have to carry
tags: [gpu, kernels, memory]
difficulty: Intermediate
---

## Statement

Every operation on a GPU is a program of its own, a *kernel*. It reads its inputs from the main memory of the GPU and writes its result there. If the next operation needs this result, it reads it again. For operations that treat each number by itself, such as adding or scaling, the way through memory takes far longer than the arithmetic.

*Fusion* puts several such operations into one kernel. A result that only the next operation needs stays on the chip, in a register, and never sees the main memory.

How much less has to be carried? A program is a list of operations in the order in which they run. Each is a pair `(result, inputs)`: the name of the tensor that it makes, and the list of the names that it reads. Every tensor here has the same size, `size` bytes.

Write two functions that return bytes.

- `traffic_apart(ops, size)`: every operation is a kernel of its own. It reads each of its inputs and writes its result.
- `traffic_fused(ops, keep, size)`: all operations are one kernel. It reads each tensor that comes from outside, once, and writes only the results whose names are in `keep`, because somebody needs them later.

### Example

A tensor is scaled and shifted, and then the original is added. Six reads and three writes become three reads and one write.

```python
ops = [("scaled", ["x", "gain"]),
       ("moved", ["scaled", "shift"]),
       ("out", ["moved", "x"])]
print(traffic_apart(ops, 100))
print(traffic_fused(ops, {"out"}, 100))
print(traffic_fused(ops, {"out", "moved"}, 100))
```

```text output
900
400
500
```

### Rules

- An input that no operation of the list makes comes from outside.
- One kernel reads a tensor once, even if it uses it several times. Squaring, `("y", ["x", "x"])`, reads `x` once.
- `keep` is a set of results of the list. It is never empty.
- Both functions return an `int`. Neither `ops` nor `keep` is changed.

### Hints

<details>
<summary>Hint 1: one kernel at a time</summary>

For a single operation: how many different names stand among its inputs? And how many results does it write?

</details>

<details>
<summary>Hint 2: what comes from outside?</summary>

Collect all names that are read anywhere, and all names that are made somewhere. Which of the first are not among the second?

</details>

## Theory

### A chain of k operations

Take $k$ operations in a row, each with one input and one result. Apart, they read $k$ tensors and write $k$, so they move $2k$. Fused, they read the first and write the last, so they move 2, no matter how long the chain is. If memory is what one waits for, the fused kernel is $k$ times faster. The arithmetic is the same in both cases.

### What keeps a result alive

For training, the backward pass needs some of the results in the middle. These have to be written, fused or not. This is why a compiler looks at the whole program, forward and backward, before it decides which tensors to keep. Sometimes it is cheaper to compute a result a second time than to write it down and read it again.

## Explanation

The names that come from outside are a difference of two sets: everything that is read, without everything that is made. A set also takes care of names that are read twice.

`x` in the example is read by the first and the last operation. The fused kernel loads it once and holds it in a register. Two reads that become one are a saving of their own, beside the results that stay on the chip.

Not everything can be fused in this way. In a matrix product, each result needs a whole row and a whole column, so it cannot be computed number by number along with its neighbors. The operations that come after it, though, can often be put at the end of its kernel, while the result is still on the chip.

`torch.compile` finds such groups by itself. [Where it has to stop](systems-perf-torch-compile-graph-compilation) is another question.

## Afterwards

<details>
<summary>What does a fused kernel save, arithmetic or memory traffic?</summary>

Memory traffic. The operations are the same, but results that are only used inside the kernel are neither written nor read again.

</details>

<details>
<summary>Five element-wise operations in a row are fused into one kernel. How much less data moves?</summary>

A fifth is left: one tensor is read and one written, instead of five and five.

</details>

<details>
<summary>Why does training limit what fusion can save?</summary>

The backward pass needs some of the results from the middle. They have to be written to memory after all.

</details>
