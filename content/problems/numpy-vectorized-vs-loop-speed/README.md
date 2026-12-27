---
name: numpy-vectorized-vs-loop-speed
title: A thousand times faster
tags: [numpy, vectorization, performance]
difficulty: Intermediate
---

## Statement

This function smooths a noisy curve. Each number of the result is the mean of `window` neighbors:

```python
def slow_moving_average(x, window):
    out = []
    for i in range(len(x) - window + 1):
        total = 0.0
        for j in range(window):
            total += x[i + j]
        out.append(total / window)
    return np.array(out)
```

It is right, and for a million numbers and a window of a thousand it needs a billion additions, which takes minutes. Write `moving_average(x, window)`, which returns the same and takes a few milliseconds, whatever the size of the window.

The way there has two steps. Take the loops out of Python, so that they run in C. And look at what is computed twice: the sums of two neighboring windows have all numbers but two in common.

```text
x           3   1   4   1   5   9        window 3
sum so far  3   4   8   9  14  23
                    |       |
            the window 4 1 5 is the difference of two of these
```

### Example

```python
x = np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0])
print(moving_average(x, 3))
print(moving_average(x, 6), moving_average(x, 1))
```

```text output
[2.66666667 2.         3.33333333 5.        ]
[3.83333333] [3. 1. 4. 1. 5. 9.]
```

### Rules

- `x` has the shape $(N,)$, and the result $(N - w + 1,)$ for a window of $w$. `window` lies between 1 and $N$.
- A million numbers with a window of 1,000 take less than half a second.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: a sum as a difference</summary>

Let $S_i$ be the sum of the first $i$ numbers. Which two of these do you need for the sum of $x_i$ to $x_{i + w - 1}$?

</details>

<details>
<summary>Hint 2: the sum of nothing</summary>

`np.cumsum(x)` begins with the first number. For the first window you also need the sum of the first *zero* numbers. How do you put a 0 in front?

</details>

<details>
<summary>Hint 3: all differences at once</summary>

You need $S_{i+w} - S_i$ for all $i$. That is an array against itself, moved by $w$ places. Two slices do it.

</details>

## Theory

### Two kinds of faster

A loop in C instead of one in Python is faster by a *factor*, some fifty to a hundred. It still needs $N \cdot w$ additions. With running sums it is about $2N$, no matter how large the window is. For $w = 1000$ this is another factor of five hundred, and it grows with $w$.

The first gain can be had for almost every program, and it is always limited. The second one needs an idea, and it has no limit. So look for repeated work first.

### What it costs

A running sum over a million numbers is large, and the difference of two large numbers loses digits. With 64-bit floats, about 10 of the 16 digits are left here, which is enough. With 32-bit floats it can go wrong visibly. Then one takes the sum in 64 bits, or a method that adds the new number and subtracts the old one.

## Explanation

`np.cumsum(x)` and a 0 in front give $S_0, \dots, S_N$, which are $N + 1$ numbers. `sums[window:] - sums[:-window]` has $N + 1 - w$ of them, the right length by itself.

`np.convolve(x, np.ones(w) / w, mode="valid")` is a single line that also runs in C. It needs $N \cdot w$ steps, though. For a window of 1,000 it takes about ten times as long as the running sums, and for one of 10,000 a hundred times.

The same trick in two dimensions is the *integral image*: the sum over any rectangle of an image from four numbers. Face detection in cameras was built on it.

## Afterwards

<details>
<summary>How do you get the sums of all windows of length w without adding w numbers each time?</summary>

From running sums: the sum of a window is the running sum at its end minus the one at its beginning.

</details>

<details>
<summary>What do you gain by moving a loop from Python to C, and what by a better method?</summary>

The first makes each step faster, by a fixed factor. The second needs fewer steps, and the gain grows with the size of the data.

</details>
