---
name: evaluation-learning-curves
title: Would more data help?
tags: [evaluation, model-selection]
difficulty: Beginner
---

## Statement

The model is not good enough. Should you pay for more data, or think of a better model? Train it on 10 % of the data, then on 30 %, then on all of it, and look at two errors each time: on the rows that it has learned from, and on validation rows that it has never seen. How the two curves lie to each other gives the answer.

Write `learning_curve(fit, X, y, X_val, y_val, sizes)`. `fit(X, y)` trains a new model and returns it as a function `predict(X)`. For each number $n$ in `sizes`, train on the first $n$ rows of `X` and `y`. Return two arrays with one mean squared error per size:

- the training error, measured on these $n$ rows,
- the validation error, measured on all of `X_val`, `y_val`.

### Example

The truth is a wave with some noise, whose variance is 0.04. A straight line is too stiff for it, a polynomial of degree 9 is not.

```python
rng = np.random.default_rng(1)
x, x_val = rng.random(1000), rng.random(1000)
y, y_val = (np.sin(6 * z) + rng.normal(0, 0.2, 1000) for z in (x, x_val))
for degree in (1, 9):
    fit = polynomial(degree)
    for errors in learning_curve(fit, x, y, x_val, y_val, [15, 50, 200, 1000]):
        print(degree, errors.round(3))
```

```text output
1 [0.13  0.153 0.207 0.208]
1 [0.225 0.213 0.213 0.21 ]
9 [0.005 0.024 0.035 0.037]
9 [2.416 0.049 0.043 0.042]
```

For the line, the two curves have met at 0.21, far above the noise, and more rows change nothing. For degree 9, the gap is huge with 15 rows, and closes as more come in, down to the noise.

### Rules

- For each size, `fit` is called once, with exactly the first $n$ rows.
- The sizes may stand in any order. The errors come in the same order.
- `polynomial(degree)` in the starter makes a `fit`.

### Hints

<details>
<summary>Hint 1: which rows for the training error?</summary>

A model that has learned from 15 rows is asked about these 15 rows. What would it mean to ask it about all 1,000?

</details>

<details>
<summary>Hint 2: one function for both errors</summary>

Both are the mean of `(predict(X) - y) ** 2`. Only the rows differ.

</details>

## Theory

### How to read the two curves

With few rows, a flexible model can hit each of them, noise included. So the training error starts low and rises with $n$, because there is more and more that it cannot learn by heart. The validation error starts high and falls. The two move toward each other.

- **They have met, and the common error is too high.** The model cannot do better, whatever you show it. More data is wasted money. It needs better features or more freedom. This is called *high bias*.
- **There is still a gap.** The model learns things from its rows that are not true elsewhere. More data closes the gap, and so does a simpler model or regularization. This is called *high variance*.

How low the curves can go at all is set by the noise: nobody can predict that part.

## Explanation

The first $n$ rows are a fair sample only if the rows are in random order. If the file is sorted by date or by class, shuffle it first.

The validation rows stay the same for all sizes. Otherwise, the curve would show differences between validation sets as well.

For small $n$, one curve wobbles a lot: 15 rows may be lucky ones. Repeat it with several shuffles and take the mean if the decision is expensive. `sklearn.model_selection.learning_curve` does that with cross-validation.

A learning curve has the number of *rows* below. The curve that you see during training, with the number of steps below, answers another question: whether to train longer.

## Afterwards

<details>
<summary>Training error and validation error have met at a value that is too high. Will more data help?</summary>

No. The model is too simple for the task or lacks the right features. It could not even fit the rows it has.

</details>

<details>
<summary>The training error is far below the validation error. What are the ways out?</summary>

More data, a simpler model, or regularization. The model has learned details of its rows that hold nowhere else.

</details>
