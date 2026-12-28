---
name: inf-batch-chunked-prefill
title: A long prompt in small bites
tags: [inference, serving, simulation]
difficulty: Advanced
---

## Statement

You read an answer that is being written, and suddenly the text stops for a second. Someone else has sent a document of 50 pages, and the server reads it in one go. All others wait. *Chunked prefill* gives every step a *budget* of tokens. The answers that are being written come first, with one token each. What is left of the budget goes to the prompts, which are read in pieces over several steps.

Follow such a server. `requests` lists a tuple `(arrival, prompt, answer)` for each request, in the order of arrival: the time in seconds, and the tokens of the prompt and of the answer. The server works in steps, one right after the other:

1. Everybody who has arrived by the start of the step takes part. If nobody has anything left to do, the server waits for the next arrival.
2. Every request whose prompt has been read writes one token. This counts as one token of the budget each.
3. What is left of the budget is given to the prompts that have not been read completely, in the order of arrival. The first gets as much as it needs, the next one what is left, and so on.
4. A step with $n$ tokens of both kinds together lasts `seconds(n)`, a function that is passed in. All new tokens appear at its end. If a prompt has been read to its end in this step, the first token of the answer appears as well.

Write `stream_times(requests, budget, seconds)`. It returns a list for each request with the times at which the tokens of its answer appear.

### Example

One answer is being written when a prompt of 2,000 tokens arrives. In one go, the text stops for 0.21 seconds. In bites of 500, the longest pause is 0.06 seconds, and the new request gets its first token a little later.

```python
def seconds(n):
    return 0.01 + n / 10000

requests = [(0.0, 10, 8), (0.02, 2000, 2)]
for budget in (5000, 500):
    first, second = stream_times(requests, budget, seconds)
    pause = max(b - a for a, b in zip(first, first[1:]))
    print(budget, round(pause, 3), round(second[0], 3))
```

```text output
5000 0.21 0.231
500 0.06 0.272
```

### Rules

- `budget`, `prompt` and `answer` are at least 1. An answer of one token is complete when the prompt has been read.
- If the writers take the whole budget, no prompt is read in this step.
- A request that has got its last token takes no part any more. `requests` is not changed, and it can be empty.

### Hints

<details>
<summary>Hint 1: the state of a request</summary>

For each request, you need to know how many tokens of its prompt are left. How many tokens of the answer there are can be read off the list of its times.

</details>

<details>
<summary>Hint 2: the order within a step</summary>

Decide first who does what in this step: the writers, and the pieces of the prompts. Then you know $n$ and the end of the step, and only then you note the times.

</details>

<details>
<summary>Hint 3: when the next step starts</summary>

If somebody is there who is not finished, at once. If not, at the next arrival. Who has not arrived yet can be recognized by comparing the arrival with the time now.

</details>

## Theory

### What the budget trades

With a budget of $C$ tokens, no step takes longer than `seconds(C)`, so this is the longest pause in any text. The price is paid by whoever sends a long prompt: it is read in several steps, and each of them carries the writers along and pays the fixed part of a step.

So a small budget gives even texts and slow first tokens, and a large one the other way round. Servers usually take from a few hundred to a few thousand tokens.

### Why it often costs nothing

A step that only writes [uses very little of the arithmetic of a GPU](inf-prefill-decode-bottleneck), because it waits for the memory. A piece of a prompt needs arithmetic and hardly any memory traffic of its own. In the same step, both fill the gaps of each other. That is why the paper on this method, Sarathi-Serve (Agrawal and others, 2024), reports more throughput at the same limits for the pauses, and not less.

## Explanation

That a prompt can be read in pieces at all is due to the cache. The keys and values of the first piece are stored, and the next piece looks at them as if all had been read at once. The result is the same to the last digit, except for rounding.

The order "writers first" is what makes the promise. If the prompts came first, a long one would push all writers aside again. There are never more writers than the budget has tokens: a request can only join them in a step that had something left.

The simulation has no limit on the memory and lets everybody in. In a real server, a new request needs a free seat and free blocks as well. The parts then come together: [seats that are filled at once](inf-batch-continuous-batching), [blocks](inf-kv-paged-attention), and a budget for each step.

## Afterwards

<details>
<summary>Why does the text of all users stop when a server reads a long prompt in one go?</summary>

All answers get their next token at the end of the step, and this step lasts as long as the reading of the whole prompt.

</details>

<details>
<summary>What is limited by the budget in chunked prefill, and who comes first?</summary>

The number of tokens in one step, and with it the length of the step. The answers that are being written get their tokens first, and the prompts share the rest.

</details>

<details>
<summary>What gets worse with a smaller budget?</summary>

The time to the first token for long prompts. They are spread over more steps.

</details>
