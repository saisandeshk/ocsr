---
name: production-ml-concept-drift-sliding-window
title: Many small signs make an alarm (CUSUM)
tags: [monitoring, drift]
difficulty: Intermediate
---

## Statement

The error of a model is measured every day. It wobbles, with a mean of 10 and a standard deviation of 1. One day it says 11.4. That happens all the time. But if it says 11 on average for two weeks, something is wrong, although no single day looks strange. An alarm that looks at one day at a time either misses this or cries every week.

*CUSUM* adds up what is too much. For each day, take $z_t$, how many standard deviations the value lies above the usual mean, and

$$S_t = \max(0,\ S_{t-1} + z_t - k), \qquad S_0 = 0$$

With $k = 0.5$, everything up to half a standard deviation counts as normal and lets the sum shrink. When $S_t$ exceeds a limit $h$, there is an alarm.

Write `cusum(values, mean, std, k=0.5, h=5.0)`. It returns the pair `(alarm, start)`: the index of the first day on which $S_t > h$, and the index of the day on which this climb began, that is, the first day after the sum was last 0. If there is no alarm, return `(None, None)`.

### Example

From day 60 on, the mean is higher by one standard deviation. Single days beyond two standard deviations do not show it: there are two in the 60 quiet days, and one in the 20 days after.

```python
rng = np.random.default_rng(9)
errors = 10 + rng.normal(size=120)
errors[60:] += 1
print((errors[:60] > 12).sum(), (errors[60:80] > 12).sum())
print(cusum(errors, mean=10, std=1))
print(cusum(10 + rng.normal(size=120), mean=10, std=1))
```

```text output
2 1
(69, 60)
(None, None)
```

### Rules

- `values` is an array of numbers in the order of the days. Days after the alarm are not looked at.
- `start` is at most `alarm`. If a single huge value sets off the alarm from 0, both are the same day.
- Only values that are too *high* count.

### Hints

<details>
<summary>Hint 1: one pass, two memories</summary>

You need the sum so far, and the day on which the present climb began. When does the second one change?

</details>

<details>
<summary>Hint 2: when the sum is 0</summary>

If the sum is 0 after today, the next climb can begin tomorrow at the earliest.

</details>

## Theory

### Why adding up helps

If nothing has changed, $z_t - k$ is $-0.5$ on average, so the sum is pulled to 0 again and again. If the mean has risen by one standard deviation, it is $+0.5$ on average, and the sum climbs, slowly but steadily. After about $h / 0.5 = 10$ days, it passes the limit. The noise of single days cancels out in a sum, and the change does not.

### Choosing k and h

$k$ is half the change that you want to find quickly, in standard deviations. $h$ decides between speed and calm. With $k = 0.5$ and $h = 5$, a quiet process gives a false alarm about every 930 days on average, and a shift of one standard deviation is found after about 10 days. With $h = 4$, it is 8 days, and a false alarm every 340.

These are averages for independent days. If a high day is often followed by another high day, false alarms come sooner. Then one finds $h$ by playing the method on old, quiet data.

## Explanation

The loop holds two numbers and needs no window. That is the difference to a sliding mean: there, one has to choose how many days belong to a window. A short one is loud, and a long one is late. The sum begins by itself where the trouble begins.

`start` is worth as much as the alarm. It says from when on the values were too high, and so, which release or which change of the data to look at.

To find values that are too low as well, run a second sum with $-z_t$.

## Afterwards

<details>
<summary>What does CUSUM add up, and why does the sum fall back to 0 in quiet times?</summary>

By how many standard deviations a value exceeds the usual mean, minus an allowance k. Without a change, this is negative on average, and the sum is cut off at 0.

</details>

<details>
<summary>Why is an alarm for single days bad at finding a small, lasting change?</summary>

Each day looks almost normal. A limit that is low enough to catch it would sound at every bit of noise. The sum collects many small signs.

</details>
