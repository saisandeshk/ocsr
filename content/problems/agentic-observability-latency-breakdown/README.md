---
name: agentic-observability-latency-breakdown
title: Two things at once. Which one was waited for? (critical path)
tags: [agents, performance]
difficulty: Intermediate
---

## Statement

An agent needs 14 seconds for an answer. According to its log, it spent 9 of them in the database, 7 in a search and 4.5 in the model. That is more than there were, since some things ran at the same time. What has to become faster, so that the person waits less? The longest one is a guess. What counts is what somebody waited for.

One finds it from the end. The answer came when the last thing had ended. This one could begin when the last thing before it had ended, and so on, back to the start.

`spans` is a list of triples `(name, start, end)`, in seconds since the start of the run. Write two functions that return a dictionary from name to seconds:

- `busy(spans)`: for each name, the sum of the durations of its spans, also if they overlap.
- `waited(spans)`: for each name, how much of the time was spent waiting for it. Begin at the end of the last span. In each round, take the span that ended last among those that have ended by now. The time between its end and now belongs to the name `"nothing"`. The whole duration of the span belongs to its own name. Go on at its start. If no span is left, the rest of the time back to 0 belongs to `"nothing"`.

### Example

```python
spans = [("model", 0, 2), ("search", 2, 6), ("database", 2, 11),
         ("search", 6, 9), ("model", 11.5, 14)]
print(busy(spans))
print(waited(spans))

faster_search = [("model", 0, 2), ("search", 2, 4), ("database", 2, 11),
                 ("search", 4, 5.5), ("model", 11.5, 14)]
print(sum(waited(faster_search).values()))
faster_database = [("model", 0, 2), ("search", 2, 6), ("database", 2, 5),
                   ("search", 6, 9), ("model", 9.5, 12)]
print(waited(faster_database))
```

```text output
{'model': 4.5, 'search': 7.0, 'database': 9.0}
{'nothing': 0.5, 'model': 4.5, 'database': 9.0}
14.0
{'nothing': 0.5, 'model': 4.5, 'search': 7.0}
```

### Rules

- A name with 0 seconds is left out of the result of `waited`.
- "Ended by now" includes a span that ends exactly now. If several ended last at the same moment, take the one that started first.
- Each span starts before it ends. The spans can be in any order. The order in the dictionaries does not matter, and the tests allow for rounding.

### Hints

<details>
<summary>Hint 1: one loop backwards</summary>

`now` begins with the largest end. As long as there are spans with `end <= now`, take the best of them and set `now` to its start. The end of a span lies after its start, so `now` gets smaller in each round.

</details>

<details>
<summary>Hint 2: check yourself</summary>

The values of `waited` add up to the whole time, from 0 to the last end.

</details>

## Theory

### The critical path

The chain from the last span back to the first is called the *critical path*. Everything on it delays the end if it takes longer. What is not on it has some room. In the example, the search could take two seconds more, and nobody would notice.

So making the search twice as fast wins nothing at all: 14 seconds remain. This surprises people again and again, since the search has 7 seconds in the log.

### How much there is to win

The database has 9 seconds on the path. If it takes only 3, one might hope for 6 seconds less. But then the search with its 7 seconds becomes the one that is waited for, and only 2 are won. The gain ends where the next one takes over. So one measures again after each step.

## Explanation

The time that belongs to `"nothing"` is not lost: the program itself is at work there, reads an answer, waits for a free line, or for a person. If it is large, the log has holes, and one should find out what happens there.

The method assumes that a span waits for the one that ended last before it. The log does not say this. A search that begins after the database has ended might have been able to begin earlier. If the program knows on what each step depends, it is better to use that.

The idea is from the 1950s. It was used to plan work on chemical plants and on the missiles of submarines, with weeks in place of seconds.

## Afterwards

<details>
<summary>Several things run at the same time. Which of them has to become faster, so that the whole gets faster?</summary>

One on the critical path: the chain that leads from the end back to the start, always over what ended last before.

</details>

<details>
<summary>A step on the critical path gets six seconds faster, and the whole only two. How can that be?</summary>

Another step, which ran at the same time, is now the one that is waited for.

</details>
