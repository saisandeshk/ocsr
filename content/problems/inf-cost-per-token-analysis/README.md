---
name: inf-cost-per-token-analysis
title: What a million tokens cost
tags: [inference, cost, hardware]
difficulty: Beginner
---

## Statement

A server writes one token for each of $B$ conversations in one *step*. In a step it reads all weights from memory once, no matter how many conversations there are, and it does the arithmetic for each of them. Both run at the same time, so the step lasts as long as the slower one:

$$t = \max\left(\frac{W}{r},\ \frac{B \cdot f}{c}\right)$$

| | |
| --- | --- |
| $W$ | the size of the weights, in bytes |
| $r$ | how many bytes the server reads per second |
| $f$ | the operations that one token takes, in FLOP |
| $c$ | how many operations the server does per second, in FLOP/s |

The server is rented by the hour. Which one gives the cheapest tokens? Write three functions. A `Server` is in the starter, with its name, its price in dollars per hour, $r$ and $c$.

- `step_seconds(server, weight_bytes, flop_per_token, batch)` returns $t$ in seconds.
- `dollars_per_million(server, weight_bytes, flop_per_token, batch)` returns the price of a million tokens, if the server runs such steps without a pause.
- `cheapest(servers, weight_bytes, flop_per_token, batch)` returns the name of the server whose tokens cost the least.

### Example

A model with 100 GB of weights that needs 100 billion operations for a token. The second server costs almost twice as much and has four times the arithmetic, but only a little more bandwidth. Which one is cheaper depends on the batch.

```python
old = Server("old", 10.0, 20e12, 2e15)
new = Server("new", 18.0, 25e12, 8e15)
for batch in (1, 50, 400):
    work = (100e9, 100e9, batch)
    prices = [round(dollars_per_million(s, *work), 3) for s in (old, new)]
    print(batch, prices, cheapest([old, new], *work))
```

```text output
1 [13.889, 20.0] old
50 [0.278, 0.4] old
400 [0.139, 0.062] new
```

### Rules

- `batch` is a whole number and at least 1. There is at least one server.
- If two servers are equally cheap, `cheapest` returns the one that comes first in the list.

### Hints

<details>
<summary>Hint 1: from an hour to a step</summary>

What does one second of the server cost? And what does one step cost, which lasts $t$ seconds?

</details>

<details>
<summary>Hint 2: from a step to a token</summary>

One step makes $B$ tokens. So its price is shared by $B$, and a million tokens cost a million times that.

</details>

## Theory

### The two halves of the price

Put the formula for $t$ into the price of a token, with $p$ dollars per second:

$$\frac{p\,t}{B} = \max\left(\frac{p\,W}{r\,B},\ \frac{p\,f}{c}\right)$$

The left part is the reading. It is shared by all conversations and falls with $B$. The right part is the arithmetic. Every token brings its own, so it does not depend on $B$ at all. The price falls as long as the left part is larger, and stays where it is from then on. The two are equal at

$$B = \frac{W}{f} \cdot \frac{c}{r}$$

For 16-bit weights, a weight has 2 bytes and takes 2 operations for each token, so $W/f$ is 1. The turning point is then $c/r$, a number of the chip alone: 100 for the old server above, 320 for the new one.

So at a small batch one pays for bandwidth, and at a large one for arithmetic. Which server is the better buy cannot be said without the batch.

## Explanation

The order of the units guards against most mistakes: dollars per hour, divided by 3600 seconds, times seconds per step, divided by tokens per step, times a million. The factor that is most often lost is the batch, or it is put in twice.

These prices are the lowest that are possible. A real server also reads the [cache of keys and values](research-vllm-kv-cache-bytes) of each conversation, and this part grows with the batch. It reaches 70 to 90 percent of its bandwidth. And it is not busy at night. Each of these makes a token dearer.

## Afterwards

<details>
<summary>Why does a larger batch make each token cheaper?</summary>

In each step the weights are read once for all conversations. More conversations share the price of this reading.

</details>

<details>
<summary>Why does the price stop falling at some batch?</summary>

From there on the arithmetic takes longer than the reading, and every token needs its own arithmetic. Nothing is shared any more.

</details>

<details>
<summary>You serve one conversation at a time. Which number of a GPU decides how fast it is?</summary>

Its memory bandwidth. More arithmetic changes nothing, because the time goes into reading the weights.

</details>
