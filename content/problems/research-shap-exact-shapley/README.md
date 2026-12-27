---
name: research-shap-exact-shapley
title: A fair share for each feature (Shapley)
tags: [explanation, combinatorics]
difficulty: Advanced
---

## Statement

A model says that this flat costs 320,000, and the average one 250,000. Which feature has added how much of the 70,000? Switch on the features one after the other, from their average value to the value of this flat, and note by how much the prediction moves. The trouble is that the result depends on the order: a garden is worth more if it is already known that the flat is in the center.

*Shapley's* answer: take every order into account, and give each feature the mean of its steps. All orders in which the same features stand before feature $i$ give the same step, so one can add up over *sets*. Let $v(S)$ be the prediction if the features in $S$ have the values of $x$ and all others the values of the baseline $b$. Then

$$\phi_i = \sum_{S \not\ni i} \frac{|S|!\,(n - |S| - 1)!}{n!}\,\big(v(S \cup \{i\}) - v(S)\big)$$

Write `shapley(f, x, baseline)`. `f` maps an array of $n$ numbers to one number, and `x` and `baseline` have the shape $(n,)$. Return the array of the $n$ shares.

### Example

The model adds 1 for the first feature, 2 for the second, and 4 more if both are there. The third one is not used at all.

```python
f = lambda z: z[0] + 2 * z[1] + 4 * z[0] * z[1]
print(shapley(f, x=np.array([1.0, 1.0, 1.0]), baseline=np.zeros(3)).round(6))
```

```text output
[3. 4. 0.]
```

The 4 that only the two together bring is divided equally between them.

### Rules

- Call `f` at most $2^n$ times, once for each set. Models are slow.
- Pass a new array to `f` each time. It may keep or change what it gets.
- $n$ is at most 12. `x` and `baseline` are not changed.

### Hints

<details>
<summary>Hint 1: a set as a number</summary>

The $2^n$ sets can be numbered from 0 to $2^n - 1$: feature $i$ belongs to the set with the number $m$ if bit $i$ of $m$ is 1, that is, if `m >> i & 1`.

</details>

<details>
<summary>Hint 2: first all values, then the shares</summary>

Compute $v$ once for every set and keep it. After that, `f` is not needed any more. If $m$ is a set without $i$, which number has the set with $i$?

</details>

## Theory

### Where the weight comes from

Among all $n!$ orders, in how many do exactly the features of $S$ stand before $i$? Those in $S$ can stand in $|S|!$ orders, and those after $i$ in $(n - |S| - 1)!$. So the fraction is the probability that a random order has exactly $S$ before $i$, and $\phi_i$ is the mean step of $i$ over all orders.

### Why this and nothing else?

Along one order, the steps add up to $v(\text{all}) - v(\text{none})$, whatever the order is. So do their means:

$$\sum_i \phi_i = f(x) - f(b)$$

A feature that never changes anything gets 0. Two features that do the same in every set get the same share. And for a sum of two models, the shares add up. Shapley showed in 1953, for players who divide their winnings, that only this formula has all four properties.

## Explanation

The solution computes all $2^n$ values first, with `np.where` choosing between `x` and the baseline. The loop over the sets without $i$ then only looks them up.

$2^n$ is the catch. For 12 features it is 4,096 calls, for 30 a billion. So nobody computes exact shares for a large model in this way. One [draws orders at random](research-shap-additivity), or uses the structure of the model: for trees and for [linear models](research-shap-linear), there are fast exact ways.

The baseline matters as much as the model. "Why is it 70,000 more" always means "more than what?".

## Afterwards

<details>
<summary>What is the Shapley value of a feature?</summary>

By how much the prediction changes when this feature is switched on, as a mean over all orders in which the features can be switched on.

</details>

<details>
<summary>What do the Shapley values of a prediction add up to?</summary>

To the difference between this prediction and that for the baseline.

</details>
