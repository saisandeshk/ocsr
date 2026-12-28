---
name: dist-training-efficiency
title: Eight cards are six times as fast. And 64?
tags: [distributed, performance]
difficulty: Intermediate
---

## Statement

A step of a training takes 80 seconds on one card and 14 on eight. That is not quite six times as fast, and it sounds good enough. So why not take 64 cards? Before anybody pays for them, the two measurements can tell what will come out.

The idea is to split the work into two parts. One is shared among the cards and gets faster with each of them. The other does not get faster at all: preparing the batch, sending gradients around, waiting for the slowest card. If this second part has the share $s$ of the time on one card, then $n$ cards need

$$t_n = t_1\left(s + \frac{1 - s}{n}\right)$$

Write three functions.

- `alone_share(one, several, cards)` finds $s$ from two measurements: `one` is $t_1$ and `several` is $t_n$ for $n$ = `cards`.
- `step_time(one, share, cards)` returns $t_n$.
- `fewest_cards(one, share, limit)` returns the smallest number of cards with which a step takes at most `limit` seconds, or `None` if no number of cards is enough.

### Example

Not even 6% of the work is not shared. With 64 cards, a step costs almost five times as much as with one, counted in seconds that are paid for.

```python
share = alone_share(80, 14, cards=8)
print(f"share {share:.1%}")
for cards in (1, 8, 64, 512):
    t = step_time(80, share, cards)
    print(f"{cards:4} cards {t:5.1f} s, {80 / t:4.1f} times as fast, "
          f"{cards * t:6.0f} card seconds")
print(fewest_cards(80, share, limit=10), fewest_cards(80, share, limit=4))
```

```text output
share 5.7%
   1 cards  80.0 s,  1.0 times as fast,     80 card seconds
   8 cards  14.0 s,  5.7 times as fast,    112 card seconds
  64 cards   5.7 s, 13.9 times as fast,    368 card seconds
 512 cards   4.7 s, 17.0 times as fast,   2416 card seconds
14 None
```

### Rules

- `cards` is at least 2 in `alone_share`, and at least 1 in `step_time`.
- `share` lies from 0 to 1. A step that takes exactly `limit` seconds is fast enough. Rounding errors in the last digits must not cost a card.
- `fewest_cards` computes its answer. It does not try one number after the other.

### Hints

<details>
<summary>Hint 1: solve for the share</summary>

Multiply the formula by $n / t_1$. What is left when you subtract 1?

</details>

<details>
<summary>Hint 2: when is no number enough?</summary>

With endless cards, only the part that is not shared is left. If this alone takes as long as the limit or longer, nothing helps.

</details>

## Theory

### The limit

However many cards there are, the program never gets more than $1/s$ times as fast. With 5.7% this is 17.5, and half of that is reached with 17 cards. After that, each card brings less than the one before. This is *Amdahl's law*.

### A way around it

The law assumes that the work stays the same. In training one can let it grow: with 64 cards one takes a batch that is 64 times as large, and the shared part takes as long as before. If the other part does not grow with it, the cards are used well. This is called *weak scaling*. It has a limit too, though it is one of learning: [from some size on, a larger batch teaches hardly more](lm-critical-batch-size).

## Explanation

The first function turns the formula around, and is worth more than it looks. Two measurements with a few cards cost little, and say what many would bring. If the share comes out differently for 2, 4 and 8 cards, that is worth knowing as well: if it grows, the cards wait for each other more and more, and the formula is too kind.

The efficiency of $n$ cards is $t_1 / (n t_n)$. Card seconds are what one pays for, and they show the same in money.

In `fewest_cards`, a result such as 14.000000000000002 must not become 15, so a billionth is taken off before rounding up.

## Afterwards

<details>
<summary>5% of a program cannot be shared among several machines. How much faster can it get at most?</summary>

20 times, no matter how many machines there are.

</details>

<details>
<summary>What is the difference between strong and weak scaling?</summary>

Strong: the same work on more machines. Weak: the work grows with the number of machines, as with a larger batch, so that each one has as much to do as before.

</details>
