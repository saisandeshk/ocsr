---
name: agentic-loop-stop-step-time-budget
title: "Budgets: when an agent has to stop"
tags: [agents, cost, llm]
difficulty: Beginner
---

## Statement

An [agent](agentic-loop-minimal-react) stops when its model says so. If the model never does, a budget has to stop it: a number of steps, a time, or a number of tokens. The last one grows faster than most people expect, because every call of the model reads the whole run again from its beginning.

- `find_loop_stop(steps, max_steps, max_seconds)` takes the log of a run, a list of `(elapsed_seconds, action)`, with the time since the start. It returns the number of the step at which the run ends, counted from 1, and the reason: `"FINISHED"` at the action `"finish"`, `"STEP_BUDGET"` when `max_steps` steps are done, `"TIME_BUDGET"` when the time has reached `max_seconds`. If nothing of this happens, it is the last step, and `"RUNNING"`.
- `tokens_read(prompt_tokens, turn_tokens)` returns for each call how many tokens the model reads. The first call reads the prompt. After that, turn `i` adds `turn_tokens[i]` tokens for good, the words of the model together with the observation.
- `calls_within(prompt_tokens, turn_tokens, max_tokens)` returns how many calls can be made before all that was read is more than `max_tokens`.

### Example

A prompt of 1000 tokens, and 500 more in each turn. The last of 20 calls reads 10,500 tokens, and all of them together read 115,000. A run of twice the length costs nearly four times as much.

```python
print(find_loop_stop([(5, "search"), (31, "read"), (40, "finish")], 10, 30))
print(tokens_read(1000, [500, 200, 900]))
for n in (20, 40):
    reads = tokens_read(1000, [500] * n)
    print(n, reads[-1], sum(reads))
print(calls_within(1000, [500] * 40, max_tokens=115_000))
```

```text output
(2, 'TIME_BUDGET')
[1000, 1500, 1700]
20 10500 115000
40 20500 430000
20
```

### Rules

- If several reasons hold at the same step, the first in this order counts: finished, steps, time.
- A budget that is reached exactly ends the run in `find_loop_stop`. In `calls_within`, a total of exactly `max_tokens` is still allowed.
- The turn of the last call is not read by anybody.
- Logs of 100,000 turns are no problem: nothing is added up twice.

### Hints

<details>
<summary>Hint 1: the order of the questions</summary>

At each step you ask up to three questions. An agent that finishes with its last allowed step has done its work. Which question comes first?

</details>

<details>
<summary>Hint 2: from call to call</summary>

What does call 4 read that call 3 has not read? You do not need to add up the whole run for it.

</details>

<details>
<summary>Hint 3: a sum of sums</summary>

What each call reads is a running sum, and what has been read so far is a running sum of those. `itertools.accumulate` makes running sums and takes a start value as `initial`.

</details>

## Theory

### Why the cost grows with the square

Let the prompt have $p$ tokens and every turn $t$. Call $i$, counted from 0, reads $p + i\,t$ tokens. For $n$ calls that is

$$\sum_{i=0}^{n-1} (p + i\,t) = n\,p + \frac{n(n-1)}{2}\,t$$

For long runs the second term wins, and it has $n^2$ in it.

## Explanation

The three questions stand in the order of the rules, and each one returns at once. That gives the priorities without any further logic. If time were asked first, a run that finished a little late would count as a failure although the answer is there.

`tokens_read` is a running sum that starts with the prompt and leaves out the last turn. `calls_within` sums it up again and counts. All terms are positive, so the totals only grow, and the count of totals within the budget is the number of calls.

Two things are done against the square. Prompt caching keeps what the model has computed for the beginning of the text, and at several providers those tokens cost about a tenth. It works only if nothing at the beginning changes, so the trace is only ever extended. And long traces are shortened: old observations are dropped or replaced by a summary, which breaks the cache once and pays off if many calls follow.

A budget in tokens or money is usually checked before a call, with the size of the next one. The step limit remains as a last defense, because it needs no measurement.

## Afterwards

<details>
<summary>Why does an agent run of twice the length cost about four times as much?</summary>

Every call reads the whole trace so far. The sizes grow evenly, and their sum grows with the square of the number of calls.

</details>

<details>
<summary>Which limits does an agent loop need?</summary>

Steps, time and tokens or money. The model decides itself when it is finished, so it cannot be the only one who decides.

</details>

<details>
<summary>What does prompt caching ask of the trace?</summary>

That its beginning stays the same from call to call. Only appending is allowed.

</details>
