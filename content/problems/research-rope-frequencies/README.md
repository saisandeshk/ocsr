---
name: research-rope-frequencies
title: Read the place off the clock hands
tags: [transformers, embeddings, papers]
difficulty: Advanced
---

## Statement

[RoPE](seq-embeddings-rope) turns each pair of numbers in a vector by an angle that grows with the place of the word. The first pair turns fast, the last one hardly moves. That is a clock with many hands: the fast ones show the exact place and come around again and again, like the second hand. The slow ones show roughly where in the text one is, like the hour hand. Together they say the place without a doubt.

Pair $i$ of a vector with `dim` numbers turns by the *speed*

$$\omega_i = \text{base}^{-2i/\text{dim}} \qquad i = 0, \dots, \tfrac{\text{dim}}2 - 1$$

in radians for each word. At place $m$, its angle is $m\,\omega_i$. But one sees only where the hand points, so $m\,\omega_i$ up to full turns of $2\pi$.

- `speeds(dim, base=10000.0)` returns all speeds, $(\text{dim}/2,)$.
- `read_place(angles, dim, base=10000.0)` gets where each hand points, $(\text{dim}/2,)$, and returns the place $m$ as an `int`. Every angle can be off by up to 0.2 in either direction, as on a clock that one sees from far away.

### Example

The hands at place 4,321, with errors. The slowest hand alone would give a place that is off by nearly three hundred.

```python
rng = np.random.default_rng(0)
hands = (4321 * speeds(16) + rng.uniform(-0.2, 0.2, size=8)) % (2 * np.pi)
print(hands.round(2))
print(round(hands[-1] / speeds(16)[-1]))
print(read_place(hands, 16))
```

```text output
[4.51 2.88 4.66 4.5  5.64 1.26 4.36 1.46]
4611
4321
```

### Rules

- `dim` is even and at least 8, and `base` is $10^4$.
- The place is a whole number from 0 up to a point where the slowest hand has made less than nine tenths of a turn.
- Angles lie between 0 and $2\pi$. Near the start, an error can push a hand below 0, and then it shows up a little under $2\pi$.

### Hints

<details>
<summary>Hint 1: begin with the slowest hand</summary>

It has not made a full turn yet. So its angle divided by its speed is a first estimate of the place. How far off can it be?

</details>

<details>
<summary>Hint 2: ask the next faster hand</summary>

It has made some number $k$ of full turns that you do not see. For each $k$, it would mean the place $(\text{angle} + 2\pi k) / \omega$. Which $k$ comes closest to your estimate? The result is a better estimate than the one before.

</details>

<details>
<summary>Hint 3: a hand close to a full turn</summary>

If the slowest hand points to more than $0.95 \cdot 2\pi$, it cannot be a real angle, by the rules. Then it is a small negative one.

</details>

## Theory

### Why each hand helps the next one

An error of 0.2 in the angle is an error of $0.2 / \omega$ words. For the slowest of 8 hands, that is about 630 words, for the fastest a fifth of a word. The way from the first to the last goes through all hands in between. A hand can be used if the estimate before it is good enough to tell its full turns apart: the error has to be less than half a turn of this hand, about $\pi / \omega$.

From one hand to the next, the speed grows by the factor $\text{base}^{2/\text{dim}}$. With 8 numbers, that is 10, and an error of 0.2 becomes an error of 2 radians in the next hand: still below $\pi$. With fewer hands, the gaps would be too large.

### Why a model needs all of them

A comparison of two words in attention sees the *difference* of their angles. The fast pairs tell a neighbor from the word after it, and look the same for a distance of 6 and of 12. The slow pairs tell near from far, and see no difference between neighbors. The model can learn for each head which of them it wants to use.

## Explanation

The base decides how far the clock reaches. With $10^4$, the slowest hand of a vector with 128 numbers needs some 54,000 words for a turn. For texts beyond that, models take a larger one: Llama 3 uses 500,000. Or they [slow down](txf-modern-rope-scaling) the hands of a finished model.

The first transformer used the same speeds in another way: it added the sine and cosine of these angles to the vectors. The picture of the clock holds for both.

Number systems work alike. The last digit of 4,321 repeats every ten numbers, the first one every ten thousand, and all together are unique.

## Afterwards

<details>
<summary>Why does RoPE use many different speeds?</summary>

Fast pairs tell neighbors apart and repeat soon. Slow ones tell near from far. Together they are unique, like the hands of a clock.

</details>

<details>
<summary>What does the base in RoPE decide?</summary>

How slow the slowest pair is, and so how long a text can be before all its angles have repeated. Longer contexts need a larger base.

</details>
