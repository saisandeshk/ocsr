---
name: agentic-observability-replay-until-failure
title: The step that lost it (replaying a run)
tags: [agents, debugging]
difficulty: Intermediate
---

## Statement

An agent has worked for 200 steps, and the result is wrong. The error shows at the end, but the mistake was made somewhere on the way, perhaps when it misread a file. To find the place, one sets the run back: the first `k` steps are taken from the log as they were, and from there on the agent goes on by itself. If it reaches the goal, nothing was lost yet after `k` steps.

`retry(k)` does this once and returns whether the goal was reached. An agent does something different each time, so one try says little. A place `k` is *saved* if at least one of `tries` tries reaches the goal, and *lost* if all of them fail.

Write `turning_point(n, retry, tries)` for a run of `n` steps. It returns the number of the step that lost the run, counted from 1: the smallest `k` that is lost. It is known that place 0 is saved and place `n` is lost, so neither is tried.

A try takes minutes and costs money. So look at no more than $\lceil \log_2 n \rceil$ places, never at the same one twice, and at each place stop as soon as a try has reached the goal.

### Example

An agent that goes wrong in step 137. Before that, it reaches the goal in 6 of 10 tries.

```python
import random

rng, tried = random.Random(1), []

def retry(k):
    tried.append(k)
    return k < 137 and rng.random() < 0.6

print(turning_point(200, retry, tries=5))
print(len(tried), "tries at the places", list(dict.fromkeys(tried)))
```

```text output
137
20 tries at the places [100, 150, 125, 137, 131, 134, 135, 136]
```

### Rules

- `n` is at least 1. With `n = 1` it was the first step, without any try.
- You can rely on this: if a place is saved, so are all before it.

### Hints

<details>
<summary>Hint 1: two borders</summary>

Keep a place that is known to be saved and one that is known to be lost, in the beginning 0 and `n`. Look in the middle, and move one of the two there. When they are neighbors, you are done.

</details>

<details>
<summary>Hint 2: stop at the first success</summary>

`any(retry(k) for _ in range(tries))` calls `retry` only until one is true.

</details>

## Theory

### Why one may halve

If there is a way to the goal from place 80, there is one from place 50 as well: do steps 51 to 80 as in the log, and then take that way. So all saved places come first, and all lost ones after them. This is what halving needs. With 200 steps, 8 places are enough instead of 199.

### How many tries?

Suppose the agent reaches the goal from a good place in 6 of 10 cases. Five tries in a row fail with the probability $0.4^5 \approx 0.01$. If it only makes it in 2 of 10 cases, they fail with $0.8^5 \approx 0.33$, and then a good place is taken for a lost one, and the search goes on in the wrong half. The harder the task, the more tries are needed at each place.

The other mistake cannot happen: a lost place never reaches the goal, however often one tries.

## Explanation

`git bisect` finds the change that broke a program in the same way, with a test in place of the agent.

What has been found is worth more than a repaired run. One knows what the model saw before this step and what it did, and can say what would have been right. That is a test for one single step, which runs in seconds, where the whole run takes an hour. A collection of such places shows what an agent has trouble with.

To set back a run, the world has to go back, too: files, tables, pages that have changed in the meantime. So one keeps a copy after each step, or lets tools answer from the log. A tool that sends mails must never run again in a replay.

## Afterwards

<details>
<summary>A run of 200 steps has failed. How does one find the step at which it was lost?</summary>

One lets the agent start again from places in the middle, and halves: if it can still reach the goal from there, the mistake comes later, otherwise earlier.

</details>

<details>
<summary>Why does one need several tries at each place?</summary>

The agent does something different each time. One failure can be bad luck. Only many in a row speak for a place that is lost.

</details>
