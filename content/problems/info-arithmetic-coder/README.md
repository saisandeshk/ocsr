---
name: info-arithmetic-coder
title: A whole message as one number (arithmetic coding)
tags: [information theory, compression, probability]
difficulty: Mastery
---

## Statement

A symbol with the probability $p$ deserves $\log_2 (1/p)$ bits. Huffman's code gives each symbol a whole number of bits, and at least one. For something that happens in 99 of 100 cases, one bit is 70 times too much. The coders in the video formats of today do better. They give the message as a whole one number between 0 and 1, and the likely symbols cost a fraction of a bit.

Start with the interval from 0 to 1. For each symbol, cut the interval into one part for each possible symbol, as wide as its probability says, in the order 0, 1, 2 and so on, and keep the part of the symbol that comes. In the end the width is the probability of the whole message, and any number inside names the message.

The probabilities come from a *model*: `model(past)` takes the list of the symbols so far and returns a list of whole numbers, the weight of each possible next symbol. The probability of symbol $s$ is its weight divided by the sum. Symbols are the numbers $0, 1, 2, \dots$ Write three functions.

- `interval(symbols, model)` returns the interval as two `Fraction`s, `(low, width)`. It goes from `low` up to, but not including, `low + width`.
- `encode(symbols, model)` returns the message as a list of bits $b_1, b_2, \dots, b_k$. They stand for the number $\sum_i b_i\, 2^{-i}$. If the message has the probability $P$, there are at most $\log_2 (1/P) + 2$ of them.
- `decode(bits, count, model)` returns the first `count` symbols of the message as a list.

Exact fractions are fine for `interval`, but they get longer with each symbol. `encode` and `decode` have to work with whole numbers of about 64 bits, however long the message is.

### Example

First the interval of three symbols. Then a coin that shows a 1 in one of 100 throws, thrown 10,000 times. Then the weather of 10,000 days, where in 95 of 100 cases a day is like the one before. `counting(k, n)` is a model that learns from the message itself what follows the last `k` symbols.

```python
fixed = lambda past: [2, 1, 1]
low, width = interval([0, 2, 1], fixed)
print(low, width, encode([0, 2, 1], fixed))

rng = np.random.default_rng(0)
coin = (rng.random(10_000) < 0.01).astype(int).tolist()
print(sum(coin), "ones:", len(encode(coin, lambda past: [99, 1])), "bits")

weather = (np.cumsum(rng.random(10_000) < 0.05) % 2).tolist()
for k in (0, 1):
    print("last", k, "days:", len(encode(weather, counting(k, 2))), "bits")
bits = encode(weather, counting(1, 2))
print(decode(bits, 10_000, counting(1, 2)) == weather)
```

```text output
7/16 1/32 [0, 1, 1, 1, 0, 0, 1]
89 ones: 736 bits
last 0 days: 10007 bits
last 1 days: 2827 bits
True
```

A code that gives each symbol its own bits needs 10,000 for the coin and 10,000 for the weather. The coder is the same in both lines about the weather. Only the model knows more.

### Rules

- Your bits for a message may differ from those in the example. What counts is that `decode` returns the message, and the length: at most $\log_2(1/P) + 2$ bits, and 0.001 more for rounding.
- More bits can follow behind those of the message, and `decode` must not be confused by them, whatever they are. If there are none left, it reads zeros. So the number that belongs to the bits has to lie in the interval of the message, no matter how the bits go on. If all sums of weights are powers of two, nothing has to be rounded, and then a test asks this of the exact interval from `interval`.
- The weights are whole numbers from 0, with a sum from 1 to $2^{32}$. A symbol with the weight 0 is impossible: `encode` raises a `ValueError` for it, and `interval` returns the width 0.
- An empty message has the interval `(0, 1)`, and `encode` may use up to 2 bits for it.
- `model` can be called several times for the same symbol. Its argument has to be a list with all symbols so far. Give it the same list that grows, since a copy for each symbol takes too long.
- 60,000 symbols, there and back, have to take less than 5 seconds. `symbols` is not changed.

### Hints

<details>
<summary>Hint 1: when is a bit certain?</summary>

Say the interval so far lies completely below $\frac12$. What do you know about the first bit, whatever comes later? Write it down, and then double the interval: the lower half becomes the new whole. What do you do if it lies completely in the upper half?

</details>

<details>
<summary>Hint 2: around the middle</summary>

An interval can get narrower and narrower and still have $\frac12$ inside. Then no bit is certain, and the whole numbers run out of digits. But if it lies between $\frac14$ and $\frac34$, you know something: if the next bit is a 1, the one after it is a 0, and the other way around. Stretch the middle half to the whole, and count how often you have done that. When the next certain bit comes, what follows it?

</details>

<details>
<summary>Hint 3: whole numbers, and the way back</summary>

Take $2^{64}$ for 1. The part of a symbol goes from `width * before // total` to `width * (before + weight) // total`, so that no gap is left between two parts. After the doublings the width is more than a quarter of the whole, so every possible symbol has some room.

The decoder has the same `low` and `width` at each moment, and the next 64 bits as a number. In which part does the number lie? Whatever the encoder does to `low`, the decoder does to this number too, and puts one new bit behind it.

</details>

## Theory

### Why two bits more are enough

An interval of the width $P$ is given. Bits $b_1, \dots, b_k$ with anything behind them fill an interval as well: from a multiple of $2^{-k}$ to the next one. We need one that lies inside. Choose the $k$ with $2^{-k} \le P/2 < 2^{-k+1}$. The first multiple of $2^{-k}$ at or above `low` is less than $2^{-k}$ away from it. Then there are at least $P - 2^{-k} \ge 2^{-k}$ left, so the interval from there to the next multiple fits. And $2^{-k+1} > P/2$ means $k < \log_2(1/P) + 2$.

So for the whole message, one pays the surprise and at most two bits. With Huffman's code one can lose up to a bit for *each symbol*.

### Why the numbers can stay small

A doubling does not lose anything: the bit that was cut off is written down. After all possible doublings, the interval is not inside the lower half, not inside the upper half and not inside the middle one. An interval with $\frac12$ inside that is not in the middle half reaches from $\frac12$ to below $\frac14$ or to above $\frac34$. So it is wider than a quarter. With $2^{64}$ for the whole, the width has at least 63 bits then, and a rounding down changes a probability by a share of about $2^{-30}$ at most, even for a weight of 1 in $2^{32}$.

### The bits that wait

Three times in a row, the interval lies in the middle half and is stretched. Then it lies in the upper half. The number is a bit above $\frac12$ in the stretched picture. In the picture before, it is above $\frac12$ too, but only half as far, and so on. So the bits are a 1 and then three zeros. If it had been the lower half, they would be a 0 and three ones. That is why one counter is enough for bits that are not known yet.

## Explanation

The model and the coder are separate. The coder is perfect up to two bits, once and for all. All progress in compression is progress in *predicting*. That is why a language model is a compressor: if it gives the right next word the probability 0.5, the word costs one bit. The number of bits per word is its loss, the [cross-entropy](math-cross-entropy) with the logarithm to base 2.

Both sides must have exactly the same model. A model that learns needs no table in the file, since the decoder has seen the same past at each step. But both have to compute the same weights to the last bit. With numbers in floating point from two different machines, the text falls apart at the first difference and stays wrong to its end. This is why the weights are whole numbers here.

The usual mistake is to forget the middle. Tests with random messages pass, since the interval seldom stays around $\frac12$ for long. Then one message comes along where it stays there until the width has shrunk to 0, and the symbols after it cannot be told apart.

The coder in the video format H.264 works with two symbols only and replaces the multiplication by a table. Newer programs such as Zstandard use a method of 2009, *asymmetric numeral systems*, which does the same with one number instead of two and is faster to decode.

## Afterwards

<details>
<summary>Why is arithmetic coding better than Huffman's code for very likely symbols?</summary>

Huffman's code needs at least one bit for each symbol. Here the interval shrinks only a little for a likely symbol, and many of them share one bit.

</details>

<details>
<summary>How can the coder write bits before the message is finished?</summary>

If the interval lies in one half, the first bit is certain whatever comes later. It is written, and the half is stretched to the whole.

</details>

<details>
<summary>Why can a model learn while it compresses, without sending what it has learned?</summary>

It learns from symbols that the decoder has decoded already. So the decoder can compute the same weights at each step.

</details>
