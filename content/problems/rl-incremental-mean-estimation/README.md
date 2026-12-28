---
name: rl-incremental-mean-estimation
title: A mean without keeping the numbers
tags: [statistics, bandits]
difficulty: Beginner
---

## Statement

A headline has been shown 1,000 times, and 31 people clicked. The next visitor comes. To know the new click rate, nobody has to look at the first 1,000 again: the old mean and the count say enough.

A mean with its count is a *state* of two numbers. Such a state can be updated by one more value, and two of them can be put together, for instance those of two servers that each saw a part of the visitors. Write both:

- `update_incremental_mean(estimate, count, reward)` returns the mean after one more value. `estimate` is the mean of the first `count` values, and `reward` is the next one.
- `merge_means(a, b)` puts two states together. Each is a pair `(mean, count)`, and so is the result.

For the update, use the form that every learning algorithm has in some way:

$$\text{new} = \text{old} + \text{step} \cdot (\text{value} - \text{old})$$

### Example

The values 4, 8 and 3 come one after the other. Then a second server, which has seen five values with the mean 2, is put on top.

```python
mean = 0.0
for count, value in enumerate([4, 8, 3]):
    mean = update_incremental_mean(mean, count, value)
    print(count + 1, mean)
print(merge_means((mean, 3), (2.0, 5)))
```

```text output
1 4.0
2 6.0
3 5.0
(3.125, 8)
```

### Rules

- `count` is the number of values *before* the new one. With `count == 0`, the old estimate has no weight at all, whatever it is.
- A state with the count 0 may have any mean, `nan` too. Merged with another state, it changes nothing. Two empty states give `(0.0, 0)`.
- No list and no loop.

### Hints

<details>
<summary>Hint 1: how big is the step?</summary>

After the new value, there are `count + 1` values, and each has the same weight. How much of the new mean belongs to the last one?

</details>

<details>
<summary>Hint 2: two means and their weights</summary>

From a mean and a count, you get the sum back. The mean of everything is the sum of everything by the number of everything. Which case has to be looked at before you divide?

</details>

## Theory

### From the sum to the step

With $n$ values so far and the mean $m_n$, the sum is $n\,m_n$. One more value $x$ gives

$$m_{n+1} = \frac{n\,m_n + x}{n + 1} = \frac{(n+1)\,m_n + x - m_n}{n+1} = m_n + \frac{1}{n+1}\,(x - m_n)$$

The bracket is the error: how far the old estimate was from what came. The step $\frac{1}{n+1}$ gets smaller, because the thousandth value says less about the mean than the second one.

### A step that does not shrink

If the step is a fixed number, such as 0.1, then the estimate forgets: a value that came $k$ steps ago has the weight $0.1 \cdot 0.9^k$. That is an exponential moving average. One takes it when the click rate itself may change with the season.

## Explanation

The update is the same calculation as `(estimate * count + reward) / (count + 1)`. The form with the step has two advantages: it never holds the whole sum, which can get large, and it shows the pattern "old + step × error" that comes back in gradient descent, in Q-learning and in batch norm's running numbers.

`merge_means` is what makes counters work on many machines. Everything that has such a merge (a count, a sum, a maximum, a mean with its count) can be computed in parts, in any order. The median has none.

A frequent mistake is to merge two means without their counts, as `(a + b) / 2`. Then a server with 5 visitors counts as much as one with 5 million.

## Afterwards

<details>
<summary>What do you have to keep to update a mean by one more value?</summary>

The mean and the number of values. The new mean is `old + (value - old) / (n + 1)`.

</details>

<details>
<summary>Two servers report the click rates 2 % and 4 %. What is missing for the rate of both together?</summary>

How many visitors each of them has seen. The common mean weighs each one by its count.

</details>
