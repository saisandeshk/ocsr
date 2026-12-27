---
name: dl-training-metric-tracking
title: A record of the training that you can trust
tags: [deep-learning, training, software]
difficulty: Beginner
---

## Statement

The loss of single batches jumps up and down so much that you cannot see whether it falls. You look at a moving average, and ask for the best value so far. Both are quickly written, and both can tell you something untrue: when a value changes after it was recorded, or when the training blew up once and left a `nan`.

Write the class `MetricTracker`.

- `record(name, value)` appends a value to the history of this metric. `value` is a number, or an array with a single element.
- `get_history(name)` returns the values as a list of `float`, and an empty list for a name that was never recorded.
- `moving_average(name, window)` returns a list of the same length. Its element $i$ is the mean of the last `window` values up to and including number $i$. At the start there are fewer, and the mean is over those there are.
- `best(name, mode="min")` returns the smallest value, or the largest with `mode="max"`. It returns `None` if there is none.

```text
values         2    4    6    8         window = 2
               └┘
               └────┘
                    └────┘
                         └────┘
average        2    3    5    7
```

### Example

The history jumps, and the average falls. The `nan` does not hide the best value.

```python
tracker = MetricTracker()
for loss in [5.0, 3.0, 4.0, 2.0, 3.0, 1.0]:
    tracker.record("loss", loss)
print([round(a, 2) for a in tracker.moving_average("loss", 3)])
tracker.record("loss", float("nan"))
print(tracker.best("loss"), tracker.get_history("loss")[-2:])
```

```text output
[5.0, 4.0, 4.0, 3.0, 3.0, 2.0]
1.0 [1.0, nan]
```

### Rules

- What was recorded stays as it was, whatever happens to the array it came from, and whatever the caller does with the list from `get_history`.
- `best` ignores `nan`. If there is nothing else, it returns `None`.
- A `nan` spoils only the averages whose window contains it.
- `window` is at least 1. A `mode` other than `"min"` and `"max"` raises a `ValueError`.

### Hints

<details>
<summary>Hint 1: what to store</summary>

An array that you append to a list is the same array, not a copy. What could you store, so that a later change to it has no effect?

</details>

<details>
<summary>Hint 2: the last few values</summary>

The window for element `i` ends with element `i`. Where does it begin, and what happens to that number for the first few elements?

</details>

<details>
<summary>Hint 3: the smallest, with a nan among them</summary>

Try `min([nan, 1])` and `min([1, nan])`. The results differ, because every comparison with `nan` is false. Sort them out before you ask. `math.isnan` recognizes them.

</details>

## Explanation

`float(value)` does two jobs. It copies the number out of the array, and it makes sure that the history contains plain numbers. In PyTorch this is the well-known leak: `losses.append(loss)` keeps the tensor, the tensor keeps the whole graph of its computation, and memory grows with every step until the program dies. `losses.append(loss.item())` keeps the number.

The window looks back only. A centered one would give a smoother curve, but its values change when later ones come in, and at the end of the curve, where you are looking, it has nothing to average.

A running sum, from which you subtract the value that leaves the window, is faster for wide windows. It never gets rid of a `nan`, though: once in the sum, it is in every average after it.

## Afterwards

<details>
<summary>Why `losses.append(loss.item())` and not `losses.append(loss)`?</summary>

The tensor keeps the graph of its computation alive, so memory grows in every step. `item()` returns a plain number.

</details>

<details>
<summary>What does `min` return for a list with a `nan` in it?</summary>

It depends on the order. Comparisons with `nan` are false, so a `nan` at the front stays, and one further back is skipped. Take the `nan` out first.

</details>
