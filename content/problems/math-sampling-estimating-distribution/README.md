---
name: math-sampling-estimating-distribution
title: Does it even out in the end?
tags: [math, probability, simulation]
difficulty: Beginner
---

## Statement

A coin has shown heads eight times in a row. "Now tails is due", many people say, "it has to even out in the end." The *law of large numbers* seems to say the same: the share of heads comes ever closer to one half. Yet the coin has no memory. Both are true, and the way to see it is to look at two numbers:

$$\text{share}_n = \frac{\text{heads among the first } n}{n}, \qquad \text{lead}_n = \text{heads} - \text{tails among the first } n$$

Write two functions. `throws` is $(G, N)$: each row is a game with $N$ throws, `True` for heads and `False` for tails.

`share_after(throws)` returns the share of heads after each throw of each game, $(G, N)$. Column 0 is the share after the first throw.

`lead_after(throws)` returns how many more heads than tails there have been after each throw, $(G, N)$, as whole numbers. It is negative if tails lead.

### Example

One game with five throws. Then 500 games with 10,000 throws: on average, how far is the share from one half, and how large is the lead of one side? The share gets better by a factor of ten. The lead gets *larger* by a factor of ten.

```python
one = np.array([[True, True, False, True, False]])
print(share_after(one).round(2), lead_after(one))

throws = np.random.default_rng(0).random((500, 10_000)) < 0.5
off = np.abs(share_after(throws) - 0.5).mean(axis=0)
lead = np.abs(lead_after(throws)).mean(axis=0)
for n in (100, 10_000):
    print(n, off[n - 1].round(4), lead[n - 1].round(1))
```

```text output
[[1.   1.   0.67 0.75 0.6 ]] [[1 2 1 2 1]]
100 0.0396 7.9
10000 0.0039 78.4
```

### Rules

- No loops in Python.
- The lead has a signed integer type, since it can be negative.
- `throws` is not changed.

### Hints

<details>
<summary>Hint 1: counting as you go</summary>

`True` counts as 1. Which NumPy function gives all sums from the start up to each place, and along which axis?

</details>

<details>
<summary>Hint 2: from heads to the lead</summary>

After $n$ throws there are $h$ heads. How many tails are there? What is the difference?

</details>

## Theory

### Why the share settles and the lead does not

Count $+1$ for heads and $-1$ for tails. The lead $L_n$ is the sum of $n$ independent numbers with the mean 0 and the variance 1. For independent numbers, variances add up:

$$\text{Var}(L_n) = n, \qquad \text{sd}(L_n) = \sqrt{n}$$

So the typical lead grows like $\sqrt{n}$. The share is $\frac{1}{2} + \frac{L_n}{2n}$. Its distance from one half is thus about $\frac{\sqrt{n}}{2n} = \frac{1}{2\sqrt{n}}$, and this goes to 0.

Nothing evens out. The old lead is not taken back. It only loses weight, as it is divided by ever more throws. After 10,000 throws, a lead of 100 is normal and is only 1% of them.

### What a poll can know

The same $\frac{1}{2\sqrt{n}}$ tells how good a share is that one has measured. With 1000 people, it is 1.6 percentage points, and twice that covers about 95% of all polls. For half the error, one has to ask *four* times as many.

## Explanation

`np.cumsum(throws, axis=1)` counts the heads along each game. Dividing by `np.arange(1, N + 1)` gives the share in one step, since NumPy lines the counter up with the last axis. Without `axis=1`, `cumsum` runs on from one game into the next.

The gambler's mistake costs real money. After eight times heads, the next throw is heads with the probability one half, if the coin is fair. If one has reason to doubt this, heads is *more* likely, not less.

The same square root stands behind many rules in machine learning. The gradient of a [batch four times as large](math-mini-batch-gradient-descent) has half the noise. A test set of 100 examples cannot tell an accuracy of 80% from one of 84%.

The mean lead in the example is about 80 and not 100: for a bell curve, the average distance from the middle is $\sqrt{2/\pi} \approx 0.8$ standard deviations.

## Afterwards

<details>
<summary>The share of heads comes closer and closer to one half. Does the number of heads come closer to the number of tails?</summary>

No. The difference grows, like the square root of the number of throws. It only gets small compared with that number.

</details>

<details>
<summary>How many more people does a poll need for half the error?</summary>

Four times as many. The error falls with the square root.

</details>

<details>
<summary>A fair coin has shown heads eight times. How likely is tails now?</summary>

One half. The coin has no memory.

</details>
