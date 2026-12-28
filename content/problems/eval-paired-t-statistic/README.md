---
name: eval-paired-t-statistic
title: The same folds, compared one by one
tags: [evaluation, statistics]
difficulty: Beginner
---

## Statement

Two models were tested on the same five folds. Fold 3 is hard for both, fold 5 is a gift. If you compare the two means, these ups and downs of the folds count as noise, and a small lead drowns in it. If you compare *fold by fold*, they cancel: what counts is only by how much one model beats the other on the same data.

Write both statistics for the scores `a` and `b`, each with the shape $(n,)$:

$$t_{\text{paired}} = \frac{\bar d}{s_d / \sqrt n} \quad \text{with } d_i = a_i - b_i, \qquad t_{\text{apart}} = \frac{\bar a - \bar b}{\sqrt{(s_a^2 + s_b^2)/n}}$$

`paired_t_statistic(a, b)` returns the first one, `apart_t_statistic(a, b)` the second. All standard deviations $s$ divide by $n - 1$.

### Example

Model `a` is ahead on every fold by about one point.

```python
a = np.array([0.81, 0.84, 0.71, 0.80, 0.92])
b = np.array([0.80, 0.82, 0.70, 0.79, 0.91])
print(round(paired_t_statistic(a, b), 2), round(apart_t_statistic(a, b), 2))
```

```text output
6.0 0.25
```

The same ten numbers: six standard errors ahead in one view, a quarter of one in the other.

### Rules

- `a` and `b` have the same length, at least 2. Otherwise raise a `ValueError`.
- If the numerator's scatter is 0, the statistic has no value: raise a `ValueError`.

### Hints

<details>
<summary>Hint 1: which scatter?</summary>

In the first formula, only one array has a standard deviation: that of the differences. `a` and `b` themselves are not needed any more.

</details>

<details>
<summary>Hint 2: a scatter of 0 and floating-point numbers</summary>

`[0.3 - 0.2, 0.2 - 0.1]` looks like twice the same number, but is it? The tests use differences that are exactly equal, so `== 0` is enough here.

</details>

## Theory

### What pairing does to the noise

For the variance of a difference,

$$\text{Var}(a - b) = \text{Var}(a) + \text{Var}(b) - 2\,\text{Cov}(a, b)$$

Without pairs, the last part is missing. But both models find the same folds hard, so their scores rise and fall together, and the covariance is large. In the example, it eats up nearly everything: the scores scatter by 0.075, the differences by 0.0045.

The same trick helps everywhere: the same test questions for two language models, the same seeds for two training runs, the same visitors before and after. Whatever makes both numbers move together drops out.

## Explanation

Pairing can only help if the pairs are real. `a[2]` and `b[2]` have to come from the same fold with the same split. If one list was sorted, the result is a number without a meaning, and no error message tells you.

Do not read off a p-value from the example too quickly. The training sets of the folds overlap, so the five differences are not independent, and the t-value of 6 is too large. [The corrected version](eval-corrected-resampled-t) puts that right.

## Afterwards

<details>
<summary>Why compare two models fold by fold and not by their means alone?</summary>

A hard fold is hard for both. In the differences, this common part cancels, and a small but steady lead becomes visible.

</details>

<details>
<summary>What has to be true for a paired comparison?</summary>

Each pair has to come from the same thing: the same fold, the same question, the same seed. And nobody may have changed the order of one of the lists.

</details>
