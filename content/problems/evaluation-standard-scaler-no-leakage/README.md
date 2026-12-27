---
name: evaluation-standard-scaler-no-leakage
title: Learn from the training rows only
tags: [machine-learning, preprocessing, data-leakage]
difficulty: Beginner
---

## Statement

Age runs from 0 to 100, income from 0 to a million. Many models only work well if all columns have about the same size. So one subtracts the mean of each column and divides by its standard deviation: afterwards, the numbers lie around 0, and most of them between $-2$ and 2.

The two numbers for each column are *learned*, like the weights of a model. And whatever is learned must come from the training rows. If the mean is taken over all rows, the test rows have had a say in it, and the test is no longer a test.

Write `standard_scale_no_leakage(X_train, X_test)`. Both are tables with $D$ columns. Return the pair of the two scaled tables: both with the mean and the standard deviation of the *training* rows.

### Example

The test row lies far outside of what the training has seen. It stays far outside.

```python
train = np.array([[1.0, 10.0], [3.0, 10.0], [5.0, 10.0]])
test = np.array([[9.0, 12.0]])
scaled_train, scaled_test = standard_scale_no_leakage(train, test)
print(scaled_train.round(3))
print(scaled_test.round(3))
```

```text output
[[-1.225  0.   ]
 [ 0.     0.   ]
 [ 1.225  0.   ]]
[[3.674 2.   ]]
```

### Rules

- The standard deviation divides by $N$, as `np.std` does.
- A column whose training values are all equal has a standard deviation of 0. Divide by 1 there. This also holds for ten times 0.1, for which a computer may give $10^{-17}$.
- Neither table is changed.

### Hints

<details>
<summary>Hint 1: one number for each column</summary>

Which axis has to disappear, so that one mean is left for each of the $D$ columns?

</details>

<details>
<summary>Hint 2: equal values that are not quite equal</summary>

For a computer, the standard deviation of ten times 0.1 may be $10^{-17}$ and not 0. Dividing by it makes a mess. What else can you compare, to find out whether all values are equal?

</details>

## Theory

### How large is the mistake, if one does it wrong?

With ten thousand rows, the mean over all of them hardly differs from the mean over the training rows, and the result is almost the same. This is why so many programs have the mistake and nobody notices. With other steps it is large. Choosing the 20 best of 10,000 columns with the help of *all* rows can make pure noise look like a model with 90% right answers. The habit protects you from the second case. So do it right in the first one too.

### Which models need it?

Those that compare columns with each other: everything that calculates distances, everything trained by gradient descent, and everything with a [price on the weights](regularized-linear-models-ridge-regression). Trees do not. A question such as "is the age above 40?" does not care about units.

## Explanation

The mean of the scaled *test* rows is not 0, and this is right. If it were, the function would have learned from them. In the example, the row is 3.7 standard deviations away from what the model knows, and the model should see that.

Asking whether the largest value equals the smallest is exact for equal values. The standard deviation of ten times 0.1 is not always exactly 0, because the mean of them is not always exactly 0.1.

`StandardScaler().fit(X_train)` learns, and `.transform(…)` applies. If you see `fit_transform(X_test)` in a program, it is this mistake.

## Afterwards

<details>
<summary>From which rows do you take the mean and the standard deviation for scaling?</summary>

From the training rows, for the training and the test table alike.

</details>

<details>
<summary>The mean of the scaled test table is not 0. Is that a mistake?</summary>

No. It shows how the test rows differ from the training rows. It would be 0 only if the test rows had been used for the mean.

</details>

<details>
<summary>Which models do not need scaled columns?</summary>

Trees and everything built from them. They ask about one column at a time.

</details>
