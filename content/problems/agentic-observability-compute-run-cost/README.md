---
name: agentic-observability-compute-run-cost
title: Why does the last step cost so much more than the first? (cost of a run)
tags: [agents, cost]
difficulty: Beginner
---

## Statement

An agent reads a file, runs a test, changes a line and runs the test again. Each step is one call of the model, and in each call the model reads everything from the beginning: the task, all answers of the tools, and its own words. The twentieth step reads what nineteen steps have piled up, although only a few lines of it are new.

`steps` is a list of pairs `(new, written)`. `new` is how many tokens have come in since the last call: the task, or the answer of a tool. `written` is how many the model writes in this step. So a step reads all new tokens up to its own, and everything that the model has written in the steps before.

Prices are dollars for a million tokens: `read` and `write`, and `cached` for what the service still knows. That is what the step before has read. What the model wrote there and what is new costs `read`. Without `cached`, everything that is read costs `read`.

- `costs(steps, read, write, cached=None)` returns the list of what each step costs, in dollars.
- `affordable(budget, step, read, write, cached=None)` returns how many steps of the same kind, all with the pair `step`, a run can have before it costs more than `budget`.

### Example

Each step brings 2,000 new tokens, and the model writes 300.

```python
step = (2000, 300)
for cached in (None, 0.5):
    c = costs([step] * 40, read=5, write=25, cached=cached)
    print(f"first {c[0]:.4f}, last {c[-1]:.4f}, together {sum(c):.2f}")
    print([affordable(dollars, step, 5, 25, cached) for dollars in (1, 4, 16)])
```

```text output
first 0.0175, last 0.4660, together 9.67
[12, 25, 51]
first 0.0175, last 0.0637, together 1.65
[28, 69, 151]
```

### Rules

- The first step knows nothing from before: all its tokens cost `read`.
- The tests allow for rounding, and no budget is hit exactly. `step` has at least one token, and the prices are above 0.

### Hints

<details>
<summary>Hint 1: two numbers to carry along</summary>

How much the last step has read, and how much it has written. The next step reads the sum of both and its new tokens.

</details>

<details>
<summary>Hint 2: how many steps fit</summary>

Add the cost of one step after the other, until the budget is exceeded. If you write the first function so that it goes on from a state, the second can use the same lines.

</details>

## Theory

### A sum of sums

If each step adds $a$ tokens, step $i$ reads about $i \cdot a$ of them, and all $n$ steps together

$$a (1 + 2 + \dots + n) = a \, \frac{n (n + 1)}{2}$$

So the cost grows with the square of the number of steps. A run that is twice as long costs four times as much. The other way round, four times the money buys only twice the steps, which the second line of the example shows.

### What the cache changes

With it, what was read before costs a tenth. The square remains, but it gets ten times smaller, and for short runs one hardly notices it. That is why programs for agents take great care that the beginning of the text never changes: a single different letter at the front, for example the time of day, and everything behind it costs the full price.

## Explanation

A token that comes in at step 3 of a run with 50 steps is read 48 times. This is why long answers of tools are so expensive, and [cutting them](agentic-truncate-tool-output) or [emptying old ones](agentic-context-window-trimming) saves more than a cheaper model would.

Another way is to give a part of the work to a second agent. It begins with an empty context, reads forty files, and returns ten lines. The first one pays for ten lines in each further step.

Some services take a little more for tokens that are put into the cache for the first time, for example a quarter more. With agents this pays off from the second step on.

## Afterwards

<details>
<summary>An agent makes twice as many steps. How much more does the run cost?</summary>

About four times as much. Each step reads everything before it again, so the sum grows with the square of the number of steps.

</details>

<details>
<summary>What does a cache change about this?</summary>

What was read before costs a small part of the price. The cost still grows with the square, but much later.

</details>
