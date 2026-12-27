---
name: agentic-loop-decompose-goal-subtasks
title: "A plan in waves: what can be done at once?"
tags: [agents, planning, graphs]
difficulty: Intermediate
---

## Statement

A larger goal is first cut into subtasks. Asked for a plan, a model gives you a list of names and pairs `(before, after)`: the second one needs the result of the first. Your program has to turn this into an order in which nothing starts too early. And since several agents can work at the same time, it wants to know which subtasks need not wait for each other.

- `order_subtasks(subtasks, dependencies)` returns the names in an order for one worker. At each place stands the first name of the list `subtasks` that is not done yet and has nothing left to wait for.
- `parallel_waves(subtasks, dependencies)` returns a list of waves for many workers. The first wave has all subtasks that wait for nothing, the second all that wait only for the first one, and so on. Within a wave, the names stand in the order of `subtasks`.

### Example

Hotel and flight need the city, and the schedule needs both. One worker has four steps, and two workers have three.

```python
subtasks = ["schedule", "hotel", "city", "flight"]
dependencies = [("city", "hotel"), ("city", "flight"),
                ("hotel", "schedule"), ("flight", "schedule")]
print(order_subtasks(subtasks, dependencies))
for wave in parallel_waves(subtasks, dependencies):
    print(wave)
```

```text output
['city', 'hotel', 'flight', 'schedule']
['city']
['hotel', 'flight']
['schedule']
```

### Rules

- A model makes mistakes in plans. If subtasks wait for each other in a circle, or a pair names a subtask that is not in the list, both functions raise a `ValueError`.
- The same pair can come twice and counts once.
- The names in `subtasks` differ. Both arguments stay as they were.

### Hints

<details>
<summary>Hint 1: turn the pairs around</summary>

What would you like to know about a subtask, to say whether it can start? Build a dict that answers this for every name.

</details>

<details>
<summary>Hint 2: cross it out</summary>

A subtask is done. What changes for all the others in your dict? And who can start now?

</details>

<details>
<summary>Hint 3: nobody can start</summary>

There are subtasks left, and every one of them waits for another. What do you know about the plan then?

</details>

## Explanation

The solution keeps a dict from each name to the set of names that it waits for. A dict remembers its order, so looking through it from the start gives the tie-break for free. Sets make a pair that comes twice harmless. With a counter per name, it would be counted twice and has to be taken off twice.

The two functions differ in one point. `order_subtasks` takes the first name that is ready, crosses it out, and starts looking again from the front. `parallel_waves` takes all that are ready at once. The names of one wave cannot depend on each other, because each of them waits for nothing.

A circle shows itself: subtasks are left, and none is ready. Without this check, the loop would run forever or stop with an error that says nothing. For a plan from a model, this is worth a clear message, since it can go back to the model as an [observation](agentic-loop-minimal-react).

The number of waves is the length of the longest chain. It says how fast the work can be done, however many workers there are. This is the same method that build tools and spreadsheets use, and [autograd](dl-core-topological-sort) sorts its graph with a relative of it.

Waves are a simple plan and not the fastest one, because each wave waits for its slowest member. Real systems start a subtask as soon as its own predecessors are done.

## Afterwards

<details>
<summary>How do you see that a plan has a circle?</summary>

At some point there are subtasks left, and every one of them waits for another one.

</details>

<details>
<summary>What does the number of waves say?</summary>

The length of the longest chain of subtasks that need each other. More workers cannot make it shorter.

</details>
