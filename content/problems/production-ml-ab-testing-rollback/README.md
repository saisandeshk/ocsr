---
name: production-ml-ab-testing-rollback
title: Look every day, and it will cry wolf
tags: [experiments, statistics]
difficulty: Intermediate
---

## Statement

An experiment runs for 28 days. Every morning somebody computes the z-value of the numbers so far, and as soon as it passes 1.96, the new version is taken back: "significant". A single look at the end would be wrong in 5 % of all cases. Twenty-eight looks give chance 28 opportunities, and one of them is enough.

You will measure how often this happens. Write

- `alarm_day(old, new, limit)`: `old` and `new` have the shape (days, visitors): 1 for a visitor who bought something, 0 for one who did not. On each day, compute the z-value from *all* visitors up to and including this day,

$$z = \frac{p_{\text{new}} - p_{\text{old}}}{\sqrt{2\,\bar p (1 - \bar p) / n}}$$

  where $n$ is the number of visitors so far in each group and $\bar p$ the mean of the two rates. Return the index of the first day with $|z| > \text{limit}$, or `None`.

- `false_alarms(days, visitors, rate, limit, runs, rng)`: the share of `runs` experiments with an alarm if *both* versions sell at the same `rate`.

### Example

```python
def share(days, limit):
    return false_alarms(days, 100, 0.2, limit, 2000, np.random.default_rng(0))

print([round(share(days, 1.96), 3) for days in (1, 7, 28)])
print(round(share(28, 3.0), 3))
```

```text output
[0.048, 0.164, 0.266]
0.019
```

Whoever looks every day for four weeks takes back every fourth harmless version.

### Rules

- As long as nobody or everybody has bought, there is no z-value, and that day gives no alarm. No warnings from NumPy.
- For each experiment, draw first `old` and then `new`, each as `(rng.random((days, visitors)) < rate).astype(int)`.
- `alarm_day` needs no loop over the visitors.

### Hints

<details>
<summary>Hint 1: everything up to today</summary>

The number of buyers per day is a sum along one axis. The number up to each day is a running sum of these: `np.cumsum`.

</details>

<details>
<summary>Hint 2: the first day that fulfills a condition</summary>

`np.flatnonzero(condition)` lists all such days, in order. What if the list is empty?

</details>

## Theory

### Why looking changes the result

If nothing is different, the z-value of each single day is above 1.96 or below −1.96 with a probability of 5 %. But the z-value does not stand still. It wanders as data comes in. The question is no longer "is it outside on the last day?", but "was it *ever* outside?" And that becomes more probable with each look. If one looks without an end, the answer is yes with certainty.

The days are not independent, since each contains the ones before. So the share is not $1 - 0.95^{28} = 76\,\%$, but it is still a quarter.

### Ways out

- *One look.* Fix the length before the start, and compute once, at the end.
- *A stricter limit.* With 28 looks, a limit of about 2.7 instead of 1.96 brings the share back to 5 %. The simulation finds it for any plan.
- *A method made for looking.* Sequential tests give p-values that may be looked at all the time. They pay with somewhat wider intervals.

## Explanation

All days are computed at once: buyers per day, running sums, z-values, and then the first one beyond the limit. The visitors of a day never have to be looked at again.

For a *rollback*, one does want to look every day, for a real loss must not go on for four weeks. That is fine with a limit that was chosen for it. What does not work is to look every day and pretend that there was one look.

The same trap waits wherever one stops as soon as the result pleases: "one more seed", "let us collect more data, it is nearly significant".

## Afterwards

<details>
<summary>Why does a test with a 5 % level give more than 5 % false alarms if you look at it every day?</summary>

Each look is another chance to cross the limit by accident, and one crossing is enough to stop. With 28 daily looks, it is about a quarter.

</details>

<details>
<summary>How can you look every day and still keep the promise of 5 %?</summary>

With a stricter limit that was chosen for this number of looks, or with a sequential test that is made for it.

</details>
