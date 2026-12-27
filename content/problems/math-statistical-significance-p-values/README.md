---
name: math-statistical-significance-p-values
title: Twenty tests, and one always hits (Holm)
tags: [statistics, hypothesis-tests]
difficulty: Intermediate
---

## Statement

A new version of an app changes nothing at all. The team looks at 20 numbers: clicks, purchases, time on the page, and so on. Each one is tested at the level of 5 %, so each has a chance of 1 in 20 to look like a hit. That at least one of them does has the probability $1 - 0.95^{20} = 64\,\%$. Somebody will write a report about it.

The simplest remedy is *Bonferroni's*: with $m$ tests, only a p-value of at most $\alpha/m$ counts. Then the chance of even one false hit is at most $\alpha$. *Holm's* method gives the same promise and finds more. It goes through the p-values from the smallest to the largest, with a limit that becomes milder each time:

1. The smallest has to be at most $\alpha/m$, the second $\alpha/(m-1)$, the third $\alpha/(m-2)$, and so on, the last one $\alpha$.
2. At the first one that misses its limit, stop. It and all larger ones are not hits.

Write `bonferroni(p_values, alpha=0.05)` and `holm(p_values, alpha=0.05)`. Both take an array of $m$ p-values in any order and return a boolean array of the same shape: `True` where the test counts as a hit.

### Example

```python
p = np.array([0.030, 0.001, 0.200, 0.011, 0.014])
print(bonferroni(p))
print(holm(p))
```

```text output
[False  True False False False]
[False  True False  True  True]
```

The limits of Holm are 0.01, 0.0125, 0.0167, 0.025 and 0.05. In sorted order, 0.001, 0.011 and 0.014 pass. 0.030 misses 0.025, and there it ends.

### Rules

- The answer stands in the order of the input, not in sorted order.
- After the first miss, nothing counts any more, even if a later p-value is below its own limit.
- A p-value that equals its limit is a hit.
- An empty array gives an empty boolean array. The input is not changed.

### Hints

<details>
<summary>Hint 1: there and back again</summary>

`order = np.argsort(p_values)` says where the smallest, the second smallest and so on stand. `result[order] = something` writes an answer in sorted order back to the right places.

</details>

<details>
<summary>Hint 2: everything up to the first miss</summary>

You have a row such as `[True, True, False, True]`, and need `[True, True, False, False]`. A running "and" does it: `np.logical_and.accumulate`. A loop with `break` does it as well.

</details>

## Theory

### Why Bonferroni keeps its promise

Let $m_0$ of the tests have no effect behind them. Each of them falls below $\alpha/m$ with the probability $\alpha/m$. The probability that at least one does is at most the sum of these:

$$m_0 \cdot \frac{\alpha}{m} \le \alpha$$

The tests need not be independent for that. "Clicks" and "time on the page" may depend on each other as they like.

### Why Holm may be milder

Look at the smallest p-value among the $m_0$ tests without an effect. A false hit can happen only if it passes its limit. In the sorted row, at most the $m - m_0$ real effects stand before it, so its limit is at most $\alpha/m_0$. The chance that one of $m_0$ values is below $\alpha/m_0$ is at most $\alpha$. So Holm's promise is as strong as Bonferroni's, and every hit of Bonferroni's is also one of Holm's. There is no reason to take the older method.

## Explanation

Both functions are a comparison. Holm's needs the sorting, and the way back to the old order, which is where most mistakes happen.

These methods limit the chance of *any* false hit. If you test 20,000 genes and want a list of candidates, that is too strict. There one limits the *share* of false ones on the list, with the method of Benjamini and Hochberg.

No formula helps if nobody writes down how many tests there were. Twenty numbers tested and one reported is the same mistake, made invisible. The same goes for looking at one number every day until it is significant.

## Afterwards

<details>
<summary>You test 20 numbers at the level of 5 %, and nothing has an effect. How probable is at least one hit?</summary>

About 64 %, if the tests are independent: $1 - 0.95^{20}$.

</details>

<details>
<summary>How does Holm's method go, and what does it have over Bonferroni's?</summary>

It compares the smallest p-value to $\alpha/m$, the next to $\alpha/(m-1)$ and so on, and stops at the first miss. The promise is the same, and it finds at least as much.

</details>
