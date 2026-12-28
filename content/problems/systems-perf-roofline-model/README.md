---
name: systems-perf-roofline-model
title: Is it the arithmetic or the memory?
tags: [performance, hardware]
difficulty: Beginner
---

## Statement

A graphics card can do 10 trillion operations per second and move 700 billion bytes per second between its memory and its cores. Which of the two decides how long your operation takes? It does both at the same time, so the slower one does:

$$t = \max\left(\frac{\text{operations}}{\text{peak}},\ \frac{\text{bytes}}{\text{bandwidth}}\right)$$

What counts is how many operations an algorithm does for each byte that it moves. Adding two vectors does very few. Multiplying two large matrices does many, because each number that was fetched is used again and again.

Write

- `add_vectors(n)` and `multiply_matrices(n)`: the pair `(operations, bytes)` for adding two vectors with $n$ numbers, and for the product of two $n \times n$ matrices. A number has 4 bytes. Each input is read once and each result is written once. The product takes $n^3$ multiplications and as many additions.
- `seconds(load, peak, bandwidth)`: the time for such a pair.
- `share_of_peak(load, peak, bandwidth)`: which share of the card's arithmetic is used in this time, from 0 to 1.

### Example

```python
card = {"peak": 10e12, "bandwidth": 700e9}
for name, load in (
    ("add", add_vectors(10**8)),
    ("multiply 50", multiply_matrices(50)),
    ("multiply 5000", multiply_matrices(5000)),
):
    time, share = seconds(load, **card), share_of_peak(load, **card)
    print(f"{name:13} {time:.1e} s, {share:.1%}")
```

```text output
add           1.7e-03 s, 0.6%
multiply 50   4.3e-08 s, 58.3%
multiply 5000 2.5e-02 s, 100.0%
```

Adding two vectors uses less than one percent of the card. No faster card with the same memory would help.

### Rules

- `operations` and `bytes` are integers.
- `peak` is in operations per second, `bandwidth` in bytes per second.

### Hints

<details>
<summary>Hint 1: count the numbers that move</summary>

How many numbers are read, and how many are written? For the vectors, two are read and one is written for each addition.

</details>

<details>
<summary>Hint 2: the share</summary>

The arithmetic alone would need $\text{operations}/\text{peak}$ seconds. Compare this with the time that it really takes.

</details>

## Theory

### The line and the roof

Divide the operations by the bytes: $I = \text{operations}/\text{bytes}$ is called the *arithmetic intensity*. In one second, the memory brings `bandwidth` bytes, and with them come $I \cdot \text{bandwidth}$ operations, but never more than the peak:

$$\text{speed} = \min(\text{peak},\ I \cdot \text{bandwidth})$$

Drawn over $I$, that is a slope that ends at a flat roof. The corner lies at $I = \text{peak}/\text{bandwidth}$, for this card at 14 operations per byte. Left of it, the memory decides, and right of it, the arithmetic.

For the vectors, $I = \frac{n}{12 n} = \frac1{12}$, for every $n$. For the matrices, $I = \frac{2n^3}{12n^2} = \frac n6$: it grows with the size. From $n = 86$ on, the product can use the full arithmetic of this card.

### What to do with it

- *Left of the corner*, better arithmetic is of no use. Move fewer bytes: smaller number formats, or [several steps in one pass](systems-perf-kernel-fusion).
- *Right of the corner*, moving fewer bytes is of no use.

## Explanation

The two formulas of the loads are the whole knowledge about the algorithm. The card enters with two numbers.

The model is an upper limit. It assumes that both work at full speed at the same time, and that everything that is needed again stays in the caches. For large matrices, that takes a [clever order of the loops](mlc-loop-tiling-interchange). Real programs reach 70 to 90 % of the roof if they are good.

In a network, nearly all operations are in the matrix products, and yet much of the time goes into the small steps in between: adding, normalizing, activations. They are few operations and many bytes.

## Afterwards

<details>
<summary>What is the arithmetic intensity of an operation, and what does it decide?</summary>

Its operations per byte that it moves. Below the ratio of peak to bandwidth of the machine, the memory sets the speed, above it the arithmetic.

</details>

<details>
<summary>Why does a card with twice the arithmetic and the same memory not add two vectors faster?</summary>

Adding does one operation for 12 bytes, so nearly all of the time is spent on moving. The arithmetic is waiting already.

</details>
