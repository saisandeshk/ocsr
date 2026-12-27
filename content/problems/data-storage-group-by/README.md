---
name: data-storage-group-by
title: A mean that several machines can share
tags: [databases, aggregation]
difficulty: Intermediate
---

## Statement

A table with ten billion rows lies on a hundred machines. To get the mean price per city, nobody sends ten billion rows to one place. Each machine works through its own rows and sends a small summary, and one of them puts the summaries together. The question is what has to stand in the summary. The mean is not enough.

Write the three steps for `SELECT key, AVG(value) … GROUP BY key`.

- `partial(rows)` goes through the pairs `(key, value)` of one machine and returns its summary: a dictionary from each key to a pair `(count, total)`, the number of its known values and their sum.
- `merge(a, b)` makes one summary from two.
- `finish(summary)` returns a dictionary from each key to its mean.

### Example

Oslo has two prices on the first machine and one on the second. The mean of all three is 18. The mean of the two means, 12 and 30, would be 21.

```python
first = partial([("Oslo", 10), ("Lima", 20), ("Oslo", 14)])
second = partial([("Oslo", 30), ("Quito", None)])
print(first)
print(finish(merge(first, second)))
```

```text output
{'Oslo': (2, 24), 'Lima': (1, 20)}
{'Oslo': 18.0, 'Lima': 20.0, 'Quito': None}
```

### Rules

- A value of `None` means "unknown". It counts neither in the number nor in the sum, as with `AVG` in SQL.
- A key that has only unknown values is in the summary with `(0, 0)`, and its mean is `None`.
- `merge` takes any two summaries, also empty ones and results of `merge`. It changes neither of them.
- The order of the keys does not matter.
- `rows` may be a generator, so go through it once.

### Hints

<details>
<summary>Hint 1: what is lost in a mean?</summary>

One machine reports "12", the other one "30". Which question do you have to ask both before you can say what the mean of all is?

</details>

<details>
<summary>Hint 2: merging</summary>

Counts can be added, and so can sums. What do you take for a key that only one of the two summaries has?

</details>

## Theory

### Which aggregates can be split?

A summary has to do two things: stay small, and lose nothing that is needed for the end. For some aggregates, there is one.

| Aggregate | Summary | Merging |
| --- | --- | --- |
| `COUNT`, `SUM` | the number itself | add |
| `MIN`, `MAX` | the number itself | the smaller, the larger |
| `AVG` | count and sum | add both |
| variance | count, sum, sum of squares | add all three |
| median | all values | nothing is saved |
| number of different values | all different values | union of the sets |

For the mean, two numbers per group are enough, whether it has ten rows or ten billion. For the median, there is no such short cut.

### In any order

Addition does not care about order or grouping: $(a + b) + c = a + (b + c)$ and $a + b = b + a$. So the summaries may arrive in any order, and they may be merged in pairs, then the pairs again. A machine that is late does not hold up the others.

## Explanation

`partial` and `finish` do the work that a loop on one machine does as well. The gain lies in the cut between them: before it, everything stays where the data are, and only one pair per group travels over the network.

Whoever divides already in `partial` cannot repair it later. A mean without its count has forgotten how much weight it has.

You can see this in a real plan. PostgreSQL shows `Partial HashAggregate` in several workers and one `Finalize` step above them. MapReduce called the first step a *combiner*, and Spark does it by itself for `groupBy().avg()`. For a median, none of them can.

One group can be far larger than all others. Without the partial step, all its rows go to the same machine, which then works while the others wait. With it, a group sends one pair per machine, however large it is.

## Afterwards

<details>
<summary>Which summary per group does a machine have to send for a mean?</summary>

The number of values and their sum. The means alone cannot be put together, because their weights are missing.

</details>

<details>
<summary>Which aggregates cannot be computed from small summaries?</summary>

The median, for example. It needs all values. Counting different values exactly needs all different values.

</details>
