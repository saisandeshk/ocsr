---
name: math-hypothesis-testing-t-test
title: Two groups that scatter differently (Welch)
tags: [statistics, hypothesis-tests]
difficulty: Intermediate
---

## Statement

Two versions of a program were measured: the old one 12 times, the new one 5 times. The new one is faster on average, but its times scatter much more. Is it really faster? The classic t-test assumes that both groups scatter alike. *Welch's* test does not, and is the one to take when nobody can promise that.

Write `welch_test(a, b)`, which returns the triple `(t, df, p)`. With the variances $s_a^2, s_b^2$ of the two groups (divided by $n - 1$), let

$$e_a = \frac{s_a^2}{n_a}, \qquad e_b = \frac{s_b^2}{n_b}$$

Then

$$t = \frac{\bar a - \bar b}{\sqrt{e_a + e_b}}, \qquad \text{df} = \frac{(e_a + e_b)^2}{\dfrac{e_a^2}{n_a - 1} + \dfrac{e_b^2}{n_b - 1}}$$

and $p$ is the probability of a value at least as far from 0 as $t$, on either side, if both groups had the same mean. `t_tail(t, df)` in the starter computes it.

### Example

```python
old = np.array([20.1, 20.4, 19.8, 20.0, 20.3, 19.9,
                20.2, 20.1, 20.0, 20.2, 19.9, 20.3])
new = np.array([18.1, 20.9, 17.2, 20.6, 18.7])
t, df, p = welch_test(old, new)
print(f"t = {t:.2f}, df = {df:.2f}, p = {p:.3f}")
```

```text output
t = 1.39, df = 4.04, p = 0.235
```

There are 17 measurements, but only about 4 degrees of freedom: what is unsure here comes almost entirely from the five that scatter.

### Rules

- `a` and `b` are arrays with one axis and at least two values each. They may have different lengths.
- If neither group scatters at all, the test cannot say anything: raise a `ValueError`.
- `df` stays a number with decimals. It is not rounded.

### Hints

<details>
<summary>Hint 1: which variance?</summary>

`np.var` divides by $n$ unless you tell it otherwise. Which argument changes that?

</details>

<details>
<summary>Hint 2: the parts that come twice</summary>

$e_a$ and $e_b$ stand in both formulas. Compute them first, and both formulas become short.

</details>

## Theory

### Signal by noise

The numerator of $t$ is the difference that was seen. The denominator is the standard error of this difference: how much it would typically change if all measurements were done again. $e_a$ is the squared standard error of the mean of `a`, and for two independent groups the squares add up. So $t = 1.39$ says that the difference is 1.39 times as large as its usual wobble.

### What the degrees of freedom are for

If the true variances were known, $t$ would follow the normal curve. They are estimated from few values, and are sometimes much too small by accident. Then $t$ becomes large without a reason. Student's t distribution has thicker tails to make up for this, and the thinner the data, the thicker the tails.

If one group contributes nearly all of the uncertainty, only its size counts. For $e_a \to 0$, the formula gives $\text{df} = n_b - 1$, which is 4 in the example. With equal variances and equal sizes, it gives $n_a + n_b - 2$.

## Explanation

`scipy.stats.ttest_ind(a, b, equal_var=False)` computes the same three numbers. Without `equal_var=False`, it is the classic test, which pools both variances. For the example, that one says $p = 0.04$: the quiet group of twelve makes the wild one look calmer than it is. That is why Welch's test is the better habit. It loses next to nothing when the variances are equal.

A p-value of 0.235 does not say that both versions are equally fast. It says that five wild measurements cannot tell. Measure the new version more often.

## Afterwards

<details>
<summary>What does Welch's test do without that the classic t-test assumes?</summary>

That both groups scatter alike. It uses the variance of each group on its own, and computes the degrees of freedom from them.

</details>

<details>
<summary>What does a t-value of 1.4 say in words?</summary>

The difference of the means is 1.4 times as large as its standard error. A wobble of this size is not unusual.

</details>
