---
name: research-shap-linear
title: Two columns that say the same share the credit
tags: [explanation, linear-models]
difficulty: Beginner
---

## Statement

For a linear model, $f(x) = w \cdot x + c$, nobody needs orders or samples. The step of feature $i$ is the same in every order: it moves from its mean $\mu_i$ to $x_i$, and the prediction moves by

$$\phi_i = w_i (x_i - \mu_i)$$

So the explanation of a linear model is exact and free. It can still mislead. If two columns say the same, such as the size in square meters and in square feet, the training can put the weight on one, on the other, or on both. The predictions are equal, and the explanations are not. What stays the same is the sum over both.

Write

- `linear_shares(w, X, x)`: the shares of a linear model with the weights `w` for the row `x`, shape $(n,)$. The means come from the background `X`, shape $(B, n)$.
- `by_group(shares, groups)`: `groups[i]` is the name of the group of feature $i$. Return a dictionary from each group to the sum of its shares, with the largest absolute value first.

### Example

Three models with the same predictions, since the second column is ten times the first.

```python
rng = np.random.default_rng(0)
size, age = rng.normal(80, 20, 500), rng.normal(30, 10, 500)
X = np.stack([size, 10 * size, age], axis=1)
x = np.array([120.0, 1200.0, 10.0])
for w in ([3.0, 0.0, -1.0], [0.0, 0.3, -1.0], [-3.0, 0.6, -1.0]):
    shares = linear_shares(np.array(w), X, x)
    print(shares.round(1))
    for name, share in by_group(shares, ["size", "size", "age"]).items():
        print("   ", name, round(share, 1))
```

```text output
[121.6   0.   19.3]
    size 121.6
    age 19.3
[  0.  121.6  19.3]
    size 121.6
    age 19.3
[-121.6  243.2   19.3]
    size 121.6
    age 19.3
```

### Rules

- The values of the dictionary are floats. Groups with the same absolute value come in the order in which they first appear in `groups`.
- No loop in `linear_shares`.

### Hints

<details>
<summary>Hint 1: the mean of what?</summary>

One mean for each feature, over the rows of the background. Along which axis?

</details>

<details>
<summary>Hint 2: adding and sorting</summary>

Fill the dictionary first, in the order of the features. `sorted` keeps the order of equal ones, also with `reverse=True`.

</details>

## Theory

### Why the order plays no role here

Switch on feature $i$ in any stage of a walk. The prediction changes by $w_i x_i - w_i \mu_i$, whatever the others are, because in a sum no part looks at the others. All steps are equal, so their mean is this step. And the shares add up:

$$\sum_i w_i (x_i - \mu_i) = f(x) - f(\mu)$$

### What cannot be known

If column 2 is ten times column 1, then $w_1 x_1 + w_2 \cdot 10\,x_1 = (w_1 + 10 w_2)\,x_1$. Only the number $w_1 + 10 w_2$ has an influence on the predictions. The data cannot say how it is split up, and so the split is an accident of the training: of the start values, the regularization, the order of the rows. In the third model of the example, a larger flat seems to be worth *less* by its square meters.

For columns that are only similar, the same happens in a milder form.

## Explanation

The sum over the group stays the same, because the accident happens inside the group. So put columns together that belong together before you show an explanation to anybody: all columns of one address, all of one one-hot encoding, all lags of one series.

The weight itself is not an importance. It depends on the unit: in kilometers, a distance has a weight a thousand times larger than in meters. The share has the unit of the prediction, so shares can be compared.

An explanation tells you what *the model* does. That a feature has a large share does not mean that changing it in the world would change the outcome.

## Afterwards

<details>
<summary>What is the share of a feature in the prediction of a linear model?</summary>

Its weight times the distance of its value from the mean: $w_i (x_i - \mu_i)$.

</details>

<details>
<summary>Two columns say nearly the same. What can you not trust in the explanation, and what helps?</summary>

How the credit is split between them. It is an accident of the training. The sum over both is stable, so show them as one group.

</details>
