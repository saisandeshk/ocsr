---
name: systems-perf-kernel-fusion
title: Five steps in one pass
tags: [performance, memory]
difficulty: Intermediate
---

## Statement

`y = np.tanh(2 * x + 1)` looks like one line and is three passes over the memory. `2 * x` reads all numbers and writes a new array. `+ 1` reads this one and writes another. Then `tanh` does the same again. If the array has 100 million numbers, none of the results in between fits into the cache, and most of the time goes into carrying them out and back in.

A *fused* kernel goes through the numbers once and does all steps on each before it goes on. In NumPy, one can come close: work on small blocks that stay in the cache. Write

- `run_fused(steps, x, block=65536)`: `steps` is a list of functions that change each number of an array by itself, such as `np.tanh`. Apply them all, one after the other, to the array `x` with $N$ numbers, but to at most `block` numbers at a time. Return a new array with the type float64.
- `bytes_moved(n, steps, fused, size=8)`: how many bytes go between the memory and the processor for `n` numbers with `size` bytes and so many `steps`. Apart, each step reads and writes all numbers. Fused, all numbers are read once and written once.

### Example

```python
seen = []
def twice(a):
    seen.append(len(a))
    return 2 * a

steps = [twice, lambda a: a + 1, np.tanh]
x = np.linspace(-1, 1, 10)
print(np.array_equal(run_fused(steps, x, block=4), np.tanh(2 * x + 1)), seen)
print([bytes_moved(10**8, 3, fused) / 1e9 for fused in (False, True)], "GB")
```

```text output
True [4, 4, 2]
[4.8, 1.6] GB
```

### Rules

- Each step gets every number exactly once, in blocks, in the order of the array.
- No array with all $N$ numbers is made except for the result.
- With an empty list of steps, the result is a copy. With `steps = 0`, `bytes_moved` is that of a copy too, for both ways.
- `x` is not changed, even if a step works in place on what it gets.

### Hints

<details>
<summary>Hint 1: which loop is outside?</summary>

Apart, the outer loop goes over the steps and the inner one, hidden in NumPy, over the numbers. What happens if you turn them around, with blocks instead of single numbers?

</details>

<details>
<summary>Hint 2: a step that works in place</summary>

`x[a:b]` is a view. A step that changes its input would change `x`. Which small copy prevents that?

</details>

## Theory

### Why it is faster, and when

The arithmetic is the same in both cases. What changes is what goes through the memory. For $S$ steps:

$$\text{apart: } 2 S N \quad\qquad \text{fused: } 2 N$$

times the size of a number. With five steps, that is a fifth. It helps where [the memory sets the speed](systems-perf-roofline-model), and simple steps on each number are always such a case: they do one operation for 16 bytes.

A block has to fit into the cache, or its results go out to the memory after all. It must not be too small either, since each call of a step has a fixed price in Python. Between a few thousand and a hundred thousand numbers, both are fine.

### Who does this for you

- `torch.compile` and XLA find chains of such steps and write one kernel for each.
- Libraries bring finished ones: a GELU, or a softmax with a cross-entropy.
- On a graphics card, one can write them by hand. Each thread keeps its number in registers from the first step to the last.

A chain ends where a step needs *other* numbers: a sum over a row, a transposition, a matrix product. That is why a softmax needs two passes and not one.

## Explanation

Turning the two loops around is all there is to it. The results in between now have the size of a block. They are overwritten while they are still in the cache, and never reach the memory.

The copy of the block costs little and protects `x`. The result is made once, in its full size, before the loop.

To see the effect, take 50 million numbers and a cheap chain, such as `2 * a`, `a + 1`, `a - 3`, and measure both ways. With `tanh` in the chain, the gain is small: `tanh` takes many operations per number, so there the arithmetic sets the speed.

## Afterwards

<details>
<summary>What does fusing several elementwise steps save?</summary>

The results in between are not written to the memory and read again. The arithmetic stays the same. S steps move 1/S of the bytes.

</details>

<details>
<summary>When can two steps not be fused in this way?</summary>

When the second one needs numbers other than the one at the same place, such as a sum over a row or a transposed array.

</details>
