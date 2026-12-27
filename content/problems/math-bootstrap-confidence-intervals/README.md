---
name: math-bootstrap-confidence-intervals
title: How sure is this number? (bootstrap)
tags: [statistics, evaluation, bootstrap]
difficulty: Intermediate
---

## Statement

A model is right in 83 of 100 test cases. With another hundred cases it might have been 79 or 88. How far can the number be trusted? If you could draw a thousand new test sets, you would see how much it moves. You have only one. The *bootstrap* takes this one as a stand-in for the world and draws from it, again and again.

Write two functions.

`bootstrap_resample(x, rng)` draws as many values from `x` as it has, each one put back after it was drawn, and returns them as an array of the same length.

`bootstrap_confidence_interval(x, statistic_fn, n_bootstrap=1000, confidence=0.95, seed=None)` draws `n_bootstrap` such samples, computes `statistic_fn` for each of them, and returns the interval in which the middle part of the results lies: for a confidence of 0.95, from the 2.5th to the 97.5th percentile. Return the pair as two floats.

`statistic_fn` can be anything that makes one number from an array: `np.mean`, `np.median`, or a function of your own.

### Example

83 right answers of 100, and then the median of some waiting times. For the median, no textbook has a simple formula. The bootstrap does not need one.

```python
right = np.array([1.0] * 83 + [0.0] * 17)
print(bootstrap_confidence_interval(right, np.mean, seed=0))
minutes = np.array([2.0, 3.0, 3.0, 4.0, 5.0, 5.0, 6.0, 8.0, 12.0, 45.0])
print(np.median(minutes), bootstrap_confidence_interval(minutes, np.median, seed=0))
```

```text output
(0.75, 0.9)
5.0 (3.0, 9.0)
```

### Rules

- Use one generator, `np.random.default_rng(seed)`, for all samples, and one call `rng.choice(x, size=len(x))` for each. So the same seed gives the same interval.
- Percentiles are those of `np.percentile`.
- `x` is not changed.

### Hints

<details>
<summary>Hint 1: which part is cut off</summary>

With a confidence of 0.95, 5% of the results lie outside, half of them below and half above. What are the two percentiles for a confidence $c$?

</details>

<details>
<summary>Hint 2: the seed</summary>

If you make a new generator from the same seed for each sample, all samples are the same, and the interval has the width 0.

</details>

## Theory

### Why it works

The data are a picture of the world they come from: values that are frequent there are frequent here. So a sample drawn from the data relates to the data about as the data relate to the world. How much the statistic moves between such samples tells how much it would move between real ones.

Drawing with putting back is what makes the samples different. Without it, each sample would be the data in another order, and every mean the same.

### What the interval says, and what not

If one repeated the whole experiment many times and computed an interval each time, about 95% of these intervals would contain the true value. It does not say that 95% of the *data* lie inside.

The bootstrap knows only what is in the data. It cannot repair a test set that was chosen badly, and with ten values the intervals are too narrow. For the largest value it fails completely: no sample can have a larger one than the data.

## Explanation

The width of the interval shrinks with the root of the number of cases. For 83 of 100 it is 15 points wide. To get to 1.5 points, one needs 10,000 cases, not 1,000. Many differences between models that are reported with one digit after the point lie far inside such an interval.

To compare two models, do not look whether their two intervals overlap. Resample the *cases*, compute the difference of the two models on each sample, and look whether the interval of the difference contains 0. The models see the same cases, and what is hard for one is often hard for the other.

If rows belong together, such as several sentences of one author, whole authors have to be drawn and not single sentences. Otherwise the interval pretends that there are more independent cases than there are.

`scipy.stats.bootstrap` does all this and offers a corrected version of the percentiles that is more accurate for skewed data.

## Afterwards

<details>
<summary>How does the bootstrap get an interval for a number, with a single set of data?</summary>

It draws many samples of the same size from the data, with putting back, computes the number for each, and takes the middle 95% of the results.

</details>

<details>
<summary>How many more test cases do you need for an interval that is ten times narrower?</summary>

A hundred times as many. The width shrinks with the root of the number.

</details>

<details>
<summary>For which statistic does the bootstrap fail?</summary>

For the largest value, for example. No sample drawn from the data can go beyond what is in them.

</details>
