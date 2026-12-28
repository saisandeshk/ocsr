---
name: python-looping-statements
title: The outage that is still going on (loops)
tags: [python, basics, loops]
difficulty: Beginner
---

## Statement

A small program asks a server once a minute whether it answers, and writes down `True` or `False`. For the report you need the outages: from which minute to which was it away? A loop finds the end of an outage when the server answers again. If it is away at the end of the log, that never happens, and the worst outage of all, the one that is still going on, is missing in the report.

Write two functions. `up` is a series of truth values, one for each minute.

- `outages(up)` returns a list of pairs `(start, stop)`, one for each stretch of minutes without an answer. `start` is its first minute, counted from 0, and `stop` is the first minute after it, as in a slice.
- `longest(up)` returns the longest one of these pairs, the earliest of several equal ones, or `None` if there was no outage.

```text
minute    0  1  2  3  4  5  6  7
up        T  F  F  T  T  F  T  F
             ----        -     -         (1, 3)  (5, 6)  (7, 8)
```

### Example

```python
log = "T F F T T F T F".split()
print(outages(x == "T" for x in log))
print(longest(x == "T" for x in log))
print(outages([True, True]), longest([]))
```

```text output
[(1, 3), (5, 6), (7, 8)]
(1, 3)
[] None
```

### Rules

- `up` can be anything that one can walk through *once*, such as an open file or a generator. It may have no length and no `up[i]`.
- An outage that lasts until the end has the number of minutes as its `stop`.
- Nothing at all in `up` is no outage: an empty list, and `None`.

### Hints

<details>
<summary>Hint 1: what does the loop have to remember?</summary>

Only one thing: when the present outage began, or `None` if there is none. Then each minute has one of two events: an outage begins, or an outage ends. In all other minutes nothing happens.

</details>

<details>
<summary>Hint 2: the end</summary>

You can look after the loop whether an outage is still open. Then you need the number of minutes, also when the loop has not run a single time. Or you let the server answer once more after the end: `itertools.chain(up, [True])`.

</details>

## Theory

### Why the last one gets lost

The loop does its work *at a change*: here the server is up, and a minute ago it was not. $n$ stretches of equal values have only $n - 1$ changes between them. So a loop that acts at changes has always one stretch left when it ends.

The same mistake is in many programs that put things together: the last batch that is not full, the last paragraph of a text without a blank line behind it, the last customer in a sorted list of orders. Tests with friendly examples do not find it, because in friendly examples all is well at the end.

An additional value behind the end that closes everything is called a *sentinel*. It costs one line and saves the second place in the program where an outage is closed.

## Explanation

With the sentinel, the end is no special case any more. The other way is right too, `if start is not None: found.append(...)` after the loop, but it says the same thing twice, and one of the two will be forgotten at the next change.

`max` returns the first of several equal ones, which is what is asked for. `default=None` is for the empty list, where `max` would raise an error.

`itertools.groupby` cuts a series into stretches of equal values and forgets none. It does not tell the positions, so one has to count along.

With an array, NumPy finds all changes at once. Put a 1 in front of the zeros and ones and a 1 behind them, and `np.diff` is -1 where an outage begins and 1 where it ends. Again it is the two additional values that make it right.

## Afterwards

<details>
<summary>A loop collects groups and writes one down when the next begins. Which one is missing?</summary>

The last one. No other begins after it, so it has to be written down after the loop, or a sentinel at the end closes it.

</details>

<details>
<summary>Why does <code>(start, stop)</code> with the first minute <em>after</em> the outage work better than with the last minute of it?</summary>

The length is `stop - start`, `up[start:stop]` is exactly this part, and an outage that ends where another one begins has the same number there.

</details>

<details>
<summary>What is a sentinel?</summary>

An additional value at the end (or at the beginning) of the data, chosen so that the end needs no treatment of its own.

</details>
