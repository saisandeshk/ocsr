---
name: agentic-parallel-stages
title: Which step may be late, and which may not? (critical path)
tags: [agents, planning]
difficulty: Intermediate
---

## Statement

A report needs a search in the web, a query to a database, a chart and a text. Some of it can go on at the same time, some has to wait for something else. How long does the whole take at least? And if one wants to be faster, which step is worth improving? For most of them, it brings nothing at all.

A plan is a dictionary: `plan[step] = (seconds, needs)`, where `needs` is a list of the steps that have to be done before this one can begin. As many steps as one likes can run at the same time.

Write `schedule(plan)`. Every step begins as soon as it can. Return the pair of

- a dictionary from step to `(begin, slack)`. `begin` is the second at which it begins. `slack` is how many seconds it could begin later without the whole taking longer.
- how many seconds the whole takes.

### Example

The steps without slack are a chain from the beginning to the end, the *critical path*.

```python
plan = {"search": (9, []), "query": (2, []), "read": (4, ["search"]),
        "chart": (3, ["query"]), "text": (6, ["read", "query"]),
        "layout": (1, ["text", "chart"])}
steps, total = schedule(plan)
for step, (begin, slack) in steps.items():
    print(f"{step:7} begins at {begin:2}, slack {slack}")
print("total:", total)
plan["search"] = (4, [])
print("a faster search:", schedule(plan)[1])
```

```text output
search  begins at  0, slack 0
query   begins at  0, slack 11
read    begins at  9, slack 0
chart   begins at  2, slack 14
text    begins at 13, slack 0
layout  begins at 19, slack 0
total: 20
a faster search: 15
```

### Rules

- The steps stand in the result in the order of the plan. They can stand there in any order: one may need a step that comes later.
- If the steps need each other in a circle, or one needs a step that is not in the plan, it is a `ValueError`.
- An empty plan takes 0 seconds.
- Several steps may have nothing after them. The whole ends with the last of them.

### Hints

<details>
<summary>Hint 1: forward</summary>

A step begins when the last of the steps that it needs has ended. If you know their ends, you know its beginning. In which order do you have to go through the steps?

</details>

<details>
<summary>Hint 2: backward</summary>

Ask for the latest possible end of each step. For a step that nobody needs, it is the end of the whole. For any other it is the earliest of the latest beginnings of those that need it.

</details>

<details>
<summary>Hint 3: a circle</summary>

`graphlib.TopologicalSorter(needs).static_order()` gives an order in which everything comes after what it needs, and raises a `CycleError`, which is a `ValueError`, if there is none.

</details>

## Theory

### Two passes

Forward, each step gets the earliest time at which it can begin. Backward, each gets the latest time at which it must end, so that the whole is not late. The difference between the latest and the earliest beginning is the slack. Both passes look at each step and each need once.

### Where work pays

Making a step faster that has slack brings nothing, since something else is waited for anyway. Making one on the critical path faster helps, but only until another chain becomes the longest. In the example the search gets 5 seconds faster and the whole as well, from 20 to 15 seconds. With a query that took 12 seconds, it would have been less.

## Explanation

The order has to be known only once. The first pass goes through it from the front, the second from the back.

Planners of buildings and rockets have used this method since the 1950s. For agents it answers two questions. Before the run: which tools should be called side by side? And after it: [which part made the user wait](agentic-observability-latency-breakdown)?

The slack belongs to a whole chain, and not to each step alone. If `query` begins 9 seconds late, `chart` has no slack left. And the times are guesses. A step with a little slack and a wide spread can become the critical one, so one watches the nearly critical steps as well.

## Afterwards

<details>
<summary>Which steps of a plan are on the critical path?</summary>

Those without slack: if one of them begins a second later, the whole ends a second later.

</details>

<details>
<summary>A step was made twice as fast, and the whole takes as long as before. Why?</summary>

It had slack. Something else was waited for, and still is.

</details>
