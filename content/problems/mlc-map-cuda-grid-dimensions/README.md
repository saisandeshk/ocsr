---
name: mlc-map-cuda-grid-dimensions
title: Which thread takes which number
tags: [gpu, cuda, kernels]
difficulty: Beginner
---

## Statement

On a GPU, the body of a loop runs in its own thread for every element. Threads are not started one by one, but in *blocks* of a fixed size, and all blocks of a launch form the *grid*. A thread knows two things about itself: which block it is in, and which place it has there. On each axis, its element is

$$\text{index} = \text{block index} \cdot \text{block size} + \text{thread index}$$

If the data do not divide evenly by the block, the last block on that axis reaches beyond the end. Its extra threads have no element and do nothing. They are idle.

Write three functions. `shape` is the size of the data on each axis and `block` the number of threads of a block on each axis. Both are tuples of the same length, from one axis to three, in the order x, y, z.

- `grid_for(shape, block)` returns how many blocks are needed on each axis, as a tuple.
- `idle_threads(shape, block)` returns how many threads of the launch have no element.
- `owner(index, block)` goes the other way. For the element at `index`, a tuple as well, it returns the pair `(block_index, thread_index)` of the thread that takes it, two tuples.

### Example

A picture with 1920 pixels in each row and 1080 rows. Blocks of 16 × 16 and of 64 × 4 both have 256 threads, but only the second fits exactly.

```python
picture = (1920, 1080)
for block in ((16, 16), (64, 4)):
    print(block, grid_for(picture, block), idle_threads(picture, block))
print(owner((1000, 700), (16, 16)))
```

```text output
(16, 16) (120, 68) 15360
(64, 4) (30, 270) 0
((62, 43), (8, 12))
```

### Rules

- All sizes are whole numbers and at least 1, and all results are whole numbers (`int`).
- They have to be exact for very large sizes too. A `float` has only about 16 digits.

### Hints

<details>
<summary>Hint 1: rounding up without floats</summary>

`n // b` rounds down. What do you have to add to `n` first, so that every rest carries over to the next whole number, and a division without a rest stays as it is?

</details>

<details>
<summary>Hint 2: who is idle?</summary>

Count all threads of all blocks, and take away the ones that have an element. Every element has exactly one thread.

</details>

<details>
<summary>Hint 3: the way back</summary>

The index is so many full blocks and a rest. Python has one function that returns both.

</details>

## Explanation

`(n + b - 1) // b` is the usual way to round up a division of whole numbers. `math.ceil(n / b)` goes through a float and is wrong from about $2^{53}$ on. `-(-n // b)` does the same as the first, since `//` always rounds down.

`divmod(i, b)` gives block and thread at once. That there is exactly one such pair for each index is why no element is taken twice and none is left out.

In a real kernel, the idle threads need a line that stops them: `if (i < n)`. Without it, they read and write behind the end of the array. A launch that rounds down instead of up has the opposite fault, which is harder to notice: the last elements never get a thread, and what stood there before stays.

The numbers of blocks and threads do not say how many run at the same time. That depends on the chip. A GPU takes as many blocks as fit, and the others wait. This is why blocks may not wait for each other.

## Afterwards

<details>
<summary>A thread has the place 5 in block 3, and a block has 128 threads. Which element is its own?</summary>

$3 \cdot 128 + 5 = 389$.

</details>

<details>
<summary>1000 elements and blocks of 256 threads. How many blocks, and how many idle threads?</summary>

4 blocks with 1024 threads, so 24 are idle.

</details>

<details>
<summary>Why does nearly every kernel begin with a check like `if (i < n)`?</summary>

Threads come in whole blocks, so there are often more of them than elements. The extra ones would read and write behind the end of the data.

</details>
