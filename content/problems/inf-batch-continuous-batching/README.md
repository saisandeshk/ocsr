---
name: inf-batch-continuous-batching
title: An empty seat is filled at once
tags: [inference, serving, simulation]
difficulty: Intermediate
---

## Statement

A server writes several answers at the same time, one token for each in every *step*. One answer has 5 tokens, another 500. If a batch stays together until all are done, the short ones are finished early, and their seats stay empty until the longest is done. *Continuous batching* gives a free seat to the next request before the next step begins.

Compare the two. A server has `slots` seats. `requests` lists a pair `(arrival, tokens)` for each request, in the order in which they arrive: the number of the step from which on it can be served, and how many tokens its answer has. Steps are counted from 0. In each step, everybody who has a seat gets one token, and who gets the last one gives the seat back at the end of the step.

Before each step $t$, seats are given to waiting requests with `arrival` $\le t$, in the order of the list:

- with `refill=True` to as many as there are free seats,
- with `refill=False` only if *all* seats are free, and then to as many as there are seats.

Write `finish_steps(requests, slots, refill)`. It returns a list with one number for each request, in the order of the list: the number of steps that are over when its answer is complete. A request with 3 tokens that gets a seat before step 0 is complete after 3 steps.

### Example

Two seats and four requests that are all there at the beginning. With seats that are filled at once, everything is done after 9 steps instead of 13.

```python
requests = [(0, 8), (0, 2), (0, 3), (0, 5)]
print(finish_steps(requests, slots=2, refill=False))
print(finish_steps(requests, slots=2, refill=True))
```

```text output
[8, 2, 11, 13]
[8, 2, 5, 10]
```

### Rules

- Every request has at least one token, and `slots` is at least 1. The list can be empty.
- If nobody has a seat and nobody is waiting, the server does nothing, and time goes on until the next arrival. Arrivals can lie far apart.
- `requests` is not changed.

### Hints

<details>
<summary>Hint 1: what has to be remembered?</summary>

For every seat that is taken: who sits there, and how many tokens are still missing. And how far you have come in the list of requests.

</details>

<details>
<summary>Hint 2: one step</summary>

First give out seats, then write one token for each, then let go who is done. In the two versions, only one condition of the first part differs.

</details>

<details>
<summary>Hint 3: nothing to do</summary>

If all seats are empty and the next request comes at step 1,000,000, do not count up to there one by one.

</details>

## Theory

### How much is lost

A batch that stays together lasts as long as its longest answer. The share of the seats that work is

$$\frac{\text{mean length}}{\text{longest length}}$$

within each batch. If answers have 100 tokens on average, and the longest of 32 has 800, seven of eight seats are empty on average. The more seats there are, the more likely a very long answer is among them, so larger batches make it worse.

If free seats are filled at once, all of them work as long as somebody is waiting.

### Why this was not always done

The idea is from the Orca paper (Yu and others, 2022). Before, a server treated a batch as one job for the GPU, from its start to its end. To change it in between, the program has to come back after every token. It also has to handle texts of different lengths in one step, and to find room for a new cache at any time. For the last part, [blocks](research-vllm-num-blocks) were the answer.

## Explanation

Both versions share one loop, and `if refill or not running` is the only difference. It is a small change with a large effect. Measured on real requests, it often brings several times the throughput.

The step that gives a new request its seat has a price that is missing here: the prompt has to be read first. All others wait during this time. What can be done about it is [the next problem](inf-batch-chunked-prefill).

Requests come in the order of the list, so a short one can wait behind a long one. Serving the shortest first would lower the mean waiting time, but nobody knows the lengths in advance.

## Afterwards

<details>
<summary>What does continuous batching do differently from static batching?</summary>

When an answer is finished, its seat goes to the next request before the next token is written. The batch does not wait for its longest answer.

</details>

<details>
<summary>In a static batch, the answers have 100 tokens on average and the longest has 400. What share of the seats works?</summary>

A quarter.

</details>
