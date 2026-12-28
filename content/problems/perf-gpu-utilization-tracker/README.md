---
name: perf-gpu-utilization-tracker
title: 100% busy, and nearly idle
tags: [performance, gpu, monitoring]
difficulty: Intermediate
---

## Statement

The monitor says that the GPU is used to 100%, and still the training is slow. Both can be true. The number that most tools show, `nvidia-smi` too, is the share of the time in which *at least one* kernel was running. A kernel that keeps a single one of the chip's processors busy counts as much as one that uses them all.

For a second number one counts the work. A chip can do a certain number of operations per second, its *peak*. How much of that was really done?

A kernel is a tuple `(start, end, operations)`: when it ran, and how many operations it did in that time, evenly spread over it. Several can run at the same moment. Write two functions for a window of time from `begin` to `end`.

- `busy(kernels, begin, end)`: the share of the window, from 0 to 1, in which at least one kernel ran.
- `used(kernels, begin, end, peak)`: the operations that were done in the window, divided by those that the chip could have done in it.

### Example

A second on a chip with a peak of 100 operations per second. The first kernel runs the whole time and does next to nothing. In the second case, two real kernels leave a gap between them.

```python
lazy = [(0.0, 1.0, 2.0)]
real = [(0.0, 0.4, 36.0), (0.3, 0.45, 4.0), (0.6, 1.0, 32.0)]
for k in (lazy, real):
    print(f"busy {busy(k, 0, 1):.0%}, used {used(k, 0, 1, peak=100):.0%}")
```

```text output
busy 100%, used 2%
busy 85%, used 72%
```

### Rules

- Where kernels overlap, the time counts once in `busy`, and the operations of all of them count in `used`.
- Of a kernel that lies partly outside of the window, only the part inside counts, with its share of the operations.
- The kernels may come in any order, and each ends after it starts. `end` is larger than `begin`.
- Without kernels, both are 0.

### Hints

<details>
<summary>Hint 1: overlaps</summary>

Go through the kernels by their start, and remember until when the time has been counted. What does the next one add, if it begins before that moment? And if it also ends before it?

</details>

<details>
<summary>Hint 2: a part of a kernel</summary>

How long is it inside of the window, compared with its whole length? The same share of its operations belongs to the window.

</details>

## Theory

### Three numbers, one below the other

- *Busy* is the time in which something runs. If it is low, the GPU is waiting for the program: for [data](perf-i-o-bottleneck), for Python, for another GPU.
- Inside of the busy time, it matters how many threads are on the processors, the [occupancy](perf-gpu-utilization).
- *Used* is what comes out at the end. For training runs of large models it is called *MFU*, model FLOPs utilization, and there only the operations count that the model needs, and not those that are done twice to save memory. Runs of large models reach about 40 to 55%.

A low first number says where to begin. A high one says nothing: whoever reads one number after the other from the memory is busy as well.

## Explanation

`until` is the moment up to which everything is counted. A kernel begins to add at `until` or at its own start, whichever is later, and one that has ended before adds nothing. With that, the same variable also cuts off what lies before the window.

`max(until, …)` is not needed at the end of the loop, since `until` is only moved forward if the kernel ends later. Without this check, a short kernel inside a long one would set the clock back, and the time after it would count twice.

## Afterwards

<details>
<summary>What does it mean if the GPU is shown as used to 100%?</summary>

Only that at least one kernel was running at any time. It says nothing about how much of the chip the kernel uses.

</details>

<details>
<summary>What is the MFU of a training run?</summary>

The operations that the model needs, per second, divided by the peak of the hardware. It shows how much of what was paid for comes out as training.

</details>
