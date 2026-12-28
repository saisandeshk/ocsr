---
name: inf-arithmetic-intensity-bottleneck
title: Which of two faster chips would you buy?
tags: [performance, hardware, cost]
difficulty: Intermediate
---

## Statement

Your network is too slow. Two new chips are for sale. One computes twice as fast as yours, the other one has a memory that is twice as fast. The first costs more, and its advertisement is louder. Which of the two makes *your* network faster?

It depends on what the layers are waiting for. A layer has to do some arithmetic and to move some bytes. The chip does both at the same time, so the slower one decides:

$$t = \max\left(\frac{\text{operations}}{\text{peak}},\; \frac{\text{bytes}}{\text{bandwidth}}\right)$$

The layers run one after the other, and their times add up. A layer is a pair `(operations, bytes)`, and a chip is a pair `(peak, bandwidth)`, in operations and bytes per second.

- `product(m, k, n, itemsize)` returns the pair for a matrix product $(m, k) \cdot (k, n)$: $2mkn$ operations, and the bytes of all three matrices, `itemsize` for each number.
- `elementwise(size, inputs, itemsize)` returns the pair for a function that joins `inputs` arrays with `size` numbers into one, with one operation for each number of the result.
- `seconds(layers, chip)` returns the time for all layers.
- `best_buy(layers, chip, offers)` gets a dict of offers, name to chip, and returns the name of the one that takes the least time, together with its speed-up: the old time divided by the new one.

### Example

A network of large products, and one with many small steps. A layer with few operations for each byte gains nothing from faster arithmetic.

```python
now = (10e12, 500e9)
offers = {"twice the arithmetic": (20e12, 500e9)}
offers["twice the memory"] = (10e12, 1000e9)
large = [product(2048, 4096, 4096, 4)] * 4
small = [product(1, 4096, 4096, 4), elementwise(4096, 2, 4)] * 4
for name, layers in (("large", large), ("small", small)):
    choice, speedup = best_buy(layers, now, offers)
    print(f"{name}: {choice}, {speedup:.2f} times as fast")
```

```text output
large: twice the arithmetic, 2.00 times as fast
small: twice the memory, 2.00 times as fast
```

### Rules

- `layers` and `offers` have at least one entry. If two offers take the same time, the first one wins.
- All sizes are whole numbers above 0. Times and speed-ups are floats.

### Hints

<details>
<summary>Hint 1: each layer waits for something else</summary>

The maximum belongs to one layer. If you add up all operations and all bytes first, a layer that waits for its memory hides behind one that does not.

</details>

<details>
<summary>Hint 2: names and times</summary>

`min(offers, key=...)` goes through the names of a dict and returns the first of the best ones.

</details>

## Theory

### Operations for each byte

What decides is the *intensity* of a layer, its operations divided by its bytes. The chip has such a number too, its peak divided by its bandwidth, 20 operations per byte in the example. A layer above it waits for the arithmetic, one below it for the memory.

A product of two large matrices has a high intensity: for $n \times n$, it is $\frac{2n^3}{3n^2 \cdot 4} = \frac n6$. It grows with the size. A matrix times a *vector* reads the whole matrix for two operations per number: half an operation per byte. That is a language model which writes for a single person, and it is why the same card answers many people at once almost as fast as one.

### Speed-ups do not add up

Twice the arithmetic makes no layer more than twice as fast, and as soon as a layer has become faster than its memory, the rest of the money is wasted. A chip should be balanced for the work that it gets, and not be good at one thing.

## Explanation

The advertised peak is that of the arithmetic. It says little about a language model that writes token by token, where the bandwidth is what counts. So tables for such models list the speed of the memory first.

Before one buys a chip, one can often change the work. Several people in one batch, half the bytes for each number, or two small steps [done in one pass](systems-perf-kernel-fusion): all of them raise the intensity, and cost nothing.

The model leaves out that data can stay in a small fast memory between two layers. So the real network is a bit better than this calculation, mostly for small arrays.

## Afterwards

<details>
<summary>What decides whether a layer gets faster on a chip with more arithmetic?</summary>

Its operations for each byte that it moves. If the memory is what it waits for, faster arithmetic changes nothing.

</details>

<details>
<summary>Why does a language model that writes for one person hardly use the arithmetic of a card?</summary>

It reads all weights for each token and does two operations with each. The card waits for its memory nearly all the time.

</details>
