---
name: agentic-success-rate-confidence-interval
title: "8 of 10 solved: how sure can you be?"
tags: [agents, evaluation, statistics]
difficulty: Intermediate
---

## Statement

An agent solves 8 of 10 test tasks. After a change it solves 9. Is it better? With so few runs, luck alone moves the number that far. A success rate should come with an interval of the true rates that go together with what you have seen.

The Wilson interval is a good one for this. With $\hat{p}$ as the measured rate, $n$ runs and $z = 1.96$ for 95%:

$$\frac{1}{1 + z^2/n}\left(\hat{p} + \frac{z^2}{2n} \;\pm\; z\sqrt{\frac{\hat{p}(1 - \hat{p})}{n} + \frac{z^2}{4n^2}}\right)$$

- `success_rate(successes, n)` returns $\hat{p}$, and 0 without any runs.
- `wilson_interval(successes, n, z=1.96)` returns the lower and the upper end, two `float`s. Without any runs, every rate is possible: `(0.0, 1.0)`.
- `runs_needed(width, z=1.96)` answers the question before a test: how many runs are needed, so that the interval is at most `width` wide? It is widest for $\hat{p} = 1/2$, so take this case. Returns an `int`.

### Example

8 of 10 may come from an agent that solves half of its tasks. With 80 of 100 this is no longer possible to believe. To see a difference of a few percent, you need hundreds of runs.

```python
for successes, n in ((8, 10), (80, 100), (10, 10)):
    low, high = wilson_interval(successes, n)
    print(success_rate(successes, n), round(low, 2), round(high, 2))
for width in (0.4, 0.1, 0.05):
    print(width, runs_needed(width))
```

```text output
0.8 0.49 0.94
0.8 0.71 0.87
1.0 0.72 1.0
0.4 21
0.1 381
0.05 1533
```

### Rules

- Both ends lie between 0 and 1, also if rounding would push them out.
- `runs_needed` finds the smallest number of runs, in one step and without trying. For a width of 1 or more it is 0.

### Hints

<details>
<summary>Hint 1: two parts</summary>

The formula has a center and a half width, and both are divided by the same number. Compute the three by themselves.

</details>

<details>
<summary>Hint 2: put in one half</summary>

With $\hat{p} = 1/2$, what is under the root? Bring both terms over $4n^2$. Then divide by $1 + z^2/n = (n + z^2)/n$.

</details>

<details>
<summary>Hint 3: turn it around</summary>

The width becomes $z / \sqrt{n + z^2}$. Solve it for $n$. Is the next whole number above or below the one that you need?

</details>

## Theory

### Where the formula comes from

Suppose the true rate is $p$. Then the measured rate scatters around it with the standard deviation $\sqrt{p(1-p)/n}$. The interval consists of all $p$ for which $\hat{p}$ is not a surprise, which means at most $z$ of those away:

$$(\hat{p} - p)^2 \le z^2\,\frac{p(1 - p)}{n}$$

This is a quadratic inequality for $p$, and its two zeros are the ends of the interval.

The simple formula from many textbooks, $\hat{p} \pm z\sqrt{\hat{p}(1-\hat{p})/n}$, puts the measured rate into the scatter in place of the true one. For 10 of 10 it gives a width of 0, as if ten runs had proved that the agent never fails.

## Explanation

The center is pulled from $\hat{p}$ toward one half, and the more so the fewer runs there are. For 10 of 10, the interval goes from 0.72 to 1.

The width falls with the root of the number of runs: half the width costs four times as many. That is why small differences between agents are so expensive to show. It gets cheaper if both agents run on the same tasks. Then you count only the tasks on which they differ, and the difficulty of the tasks cancels.

The interval covers luck and nothing else. If the ten tasks are not like the ones in real use, more runs do not help. And ten runs of one task are not ten tasks: they say how reliable the agent is on this one.

The function `proportion_confint` in statsmodels has this interval under `method="wilson"`.

## Afterwards

<details>
<summary>Agent A solves 8 of 10 tasks, agent B 9 of 10. What do you know?</summary>

Almost nothing about which one is better. Both intervals are about 0.4 wide and cover each other for the most part.

</details>

<details>
<summary>You want the interval to be half as wide. How many more runs?</summary>

Four times as many. The width falls with the root of the number.

</details>

<details>
<summary>What is wrong with p ± z·sqrt(p(1-p)/n) for 10 of 10?</summary>

It gives a width of 0. The scatter is computed from the measured rate, and at 1 there seems to be none.

</details>
