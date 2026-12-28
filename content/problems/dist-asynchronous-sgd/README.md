---
name: dist-asynchronous-sgd
title: Eight cards that never wait, and gradients that come late (asynchronous SGD)
tags: [distributed, optimization]
difficulty: Advanced
---

## Statement

When eight cards train together, each step waits for the slowest one. One could let them run freely: whoever has finished a gradient sends it, the weights change at once, and the card goes on with the newest weights. Nobody waits, and there are eight times as many steps. The catch is that while one card was calculating, the seven others have changed the weights. Its gradient belongs to weights of seven steps ago.

What does such an old gradient do? Look at one weight. With the learning rate $\eta$, the slope $g$ and a delay of $\tau$ steps:

$$w_{t+1} = w_t - \eta\, g(w_{t - \tau})$$

In the first steps, where there is no weight that old, the first weight is used. Write three functions.

- `descend(slope, w, rate, delay, steps)` returns the list of the weights, the first one and the one after each step.
- `works(rate, delay)` answers for the bowl $w^2/2$, whose slope is $w$, whether the steps lead to its lowest point. Start at 1 and take 2,000 steps. They do if the largest $|w|$ after the last thousand steps is smaller than the largest one before, the start included.
- `largest_rate(delay)` returns the largest of the rates 0.01, 0.02, 0.03, … that works.

### Example

First, seven steps with a rate of 0.9, on time and three steps late. Then the largest rate for 1, 2, 4, 8 and 16 cards, and what it makes together with the number of cards.

```python
slope = lambda w: w
for delay in (0, 3):
    print([round(w, 2) for w in descend(slope, 1.0, 0.9, delay, 7)])
for cards in (1, 2, 4, 8, 16):
    rate = largest_rate(delay=cards - 1)
    print(cards, rate, round(cards * rate, 2))
```

```text output
[1.0, 0.1, 0.01, 0.0, 0.0, 0.0, 0.0, 0.0]
[1.0, 0.1, -0.8, -1.7, -2.6, -2.69, -1.97, -0.44]
1 1.99 1.99
2 0.99 1.98
4 0.44 1.76
8 0.2 1.6
16 0.1 1.6
```

### Rules

- `delay` is at least 0, and `steps` can be 0.
- If a rate works, all smaller ones do as well. 0.01 works for every delay that is asked for.
- "After the last thousand steps" means the weights with the numbers 1001 to 2000 in the list, and "before" those with the numbers 0 to 1000.

### Hints

<details>
<summary>Hint 1: the weight of so many steps ago</summary>

If the list has the weight after every step, the one that belongs to step $t$ stands at place $t - \tau$. What about the first steps?

</details>

<details>
<summary>Hint 2: go up until it breaks</summary>

Count the hundredths, and stop as soon as the next one does not work any more.

</details>

## Theory

### Why an old slope goes too far

Think of steering a ship by a view that is a minute old. You see that you are too far to the left and turn to the right, and you go on turning although the ship has long been on course, because you do not see it yet. By the time you do, it is much too far to the right. The later the view, the more gently you have to steer.

For the bowl, the limit can be computed. Steps with the delay $\tau$ work as long as

$$\eta < 2 \cos\left(\frac{\pi\, \tau}{2\tau + 1}\right)$$

That is 2 without a delay, 1 with a delay of one step, and for longer ones about $\pi / (2\tau + 1)$. So with $n$ cards, there are $n$ times as many steps, and each may be only about $1/n$ as long. What was won by not waiting is lost again, nearly to the last bit.

## Explanation

The list of all weights makes the delay a matter of one index. A real server of weights keeps no history: the delay comes about because each card holds a copy that gets older while it calculates.

If this were all, nobody would have tried it. It pays when the noise of small batches, and not the shape of the loss, is what limits the learning rate, because then the steps are short anyway. Around 2012 the first very large networks were trained in this way. Today nearly everybody waits: the cards of one machine are equally fast, fast networks have made the waiting short, and a run in which the order of the steps is left to chance can never be repeated.

The idea lives on where waiting is really expensive: when machines all over the world train together, and in reinforcement learning, where some cards write answers with weights that are a little old while others learn.

## Afterwards

<details>
<summary>What is a stale gradient?</summary>

One that was computed at older weights than those it changes, because others have changed them in the meantime.

</details>

<details>
<summary>Why does asynchronous training with n cards not learn n times as fast?</summary>

The gradients come late, by about $n$ steps. To stay stable the learning rate has to be smaller by about the same factor by which there are more steps.

</details>
