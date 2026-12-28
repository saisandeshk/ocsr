---
name: inf-roofline-model-analysis
title: "The roofline: is the chip waiting for its memory?"
tags: [inference, performance, gpu]
difficulty: Beginner
---

## Statement

A GPU has two speeds: how fast it computes, and how fast it reads and writes its memory. A layer needs both, and the slower one decides. If a layer does little work with each byte that it moves, the arithmetic units sit idle, and a faster chip with the same memory changes nothing.

What matters is the intensity of a layer, the number of operations per byte. Drawn against it, the speed that can be reached looks like a roof:

```text
operations
per second
   peak  │          ______________
         │         /
         │        /
         │       /   bandwidth × intensity
         │      /
         └───────────────────────── intensity
                  ▲
                  ridge = peak / bandwidth
```

- `gemm_intensity(M, N, K, itemsize)` returns the intensity of a matrix product `(M, K) @ (K, N)`. It does $2MNK$ operations, a product and an addition each. It moves both inputs and the output once, with `itemsize` bytes per number.
- `attainable(intensity, peak_flops, bandwidth)` returns the height of the roof, in operations per second.
- `layer_times(layers, peak_flops, bandwidth)` takes a list of `(name, flops, bytes)`. It returns a list of `(name, limit, seconds)`, where `limit` is `"compute"` or `"memory"`, whichever takes longer.

### Example

A chip with 312 trillion operations and 2 trillion bytes per second. A large matrix product keeps it busy. The same matrix with one vector uses less than 1% of it.

```python
peak, bandwidth = 312e12, 2e12
print(peak / bandwidth)
for M in (4096, 1):
    i = gemm_intensity(M, 4096, 4096, itemsize=2)
    print(M, round(i, 2), round(attainable(i, peak, bandwidth) / peak, 4))
print(layer_times([("matmul", 3e12, 6e9), ("add", 1e9, 1.2e10)], peak, bandwidth))
```

```text output
156.0
4096 1365.33 1.0
1 1.0 0.0064
[('matmul', 'compute', 0.009615384615384616), ('add', 'memory', 0.006)]
```

### Rules

- The chip computes and moves data at the same time, so a layer takes as long as the longer of the two, not their sum.
- If both take equally long, the limit is `"compute"`.
- All three return plain Python `float`s, the last one inside of its tuples.

### Hints

<details>
<summary>Hint 1: count the numbers</summary>

How many numbers do the two inputs have, and how many the output? How many bytes is that?

</details>

<details>
<summary>Hint 2: a slope with a lid</summary>

If a layer does 10 operations per byte and 2 bytes arrive per second, how many operations are possible? And what if the chip can only do 15?

</details>

## Explanation

The intensity of a matrix product with one vector is about 1 operation per byte in `float16`: every number of the matrix is read, used for one product and one addition, and not needed again. With 4096 vectors at once, each number is used 4096 times after it has been read. That is why large batches are the main tool against waiting for memory.

The ridge belongs to the chip. Here it is 156 operations per byte. Whatever lies left of it is limited by memory: normalization, additions, activation functions, and writing one word at a time. Whatever lies right of it is limited by arithmetic: training and long prompts.

The answer tells you what to try. For a layer that waits for memory, smaller numbers help twice, since half the bytes also means double the intensity, and so does joining several small steps into one, so that intermediate results never leave the chip. For a layer that is limited by arithmetic only fewer operations or a faster chip help.

The roof is an upper bound. Real layers stay below it, because data also passes through several levels of caches, and because units do not all have work in each cycle. Tools such as `nvidia-smi` do not show the difference: they report 100% use as long as any kernel is running.

## Afterwards

<details>
<summary>What is the arithmetic intensity of a layer?</summary>

The number of operations per byte that it moves to or from memory.

</details>

<details>
<summary>A layer is limited by memory. What does a chip with twice the arithmetic bring?</summary>

Nothing. Faster memory helps, or fewer bytes, or more work per byte, such as a larger batch.

</details>

<details>
<summary>Why does a matrix times one vector run at 1% of the speed of a GPU?</summary>

Each number of the matrix is read for a single product and addition. The memory cannot deliver fast enough.

</details>
