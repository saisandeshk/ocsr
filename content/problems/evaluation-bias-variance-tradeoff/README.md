---
name: evaluation-bias-variance-tradeoff
title: Two ways to be wrong
tags: [machine-learning, statistics, overfitting]
difficulty: Intermediate
---

## Statement

A straight line through data from a curve is wrong in the same way every time, whatever data one collects. A polynomial of degree 9 is different: it follows every accident of the data, and with the next sample it looks quite different. The first error is called *bias*, the second one *variance*. To see them apart, one needs something that one never has in practice: many training sets from the same source.

On the computer, one can make them. Write two functions. Two more are there already: `fit_polynomial(x, y, degree)` returns the coefficients, and `predict_polynomial(coefficients, x)` the values.

`many_predictions(truth, x, noise, degree, x_new, repeats, rng)` makes `repeats` training sets with the inputs `x`, $(N,)$, and the outputs `truth(x)` plus normal noise with the standard deviation `noise`. It fits a polynomial to each of them, and returns all predictions at `x_new`, $(\text{repeats}, M)$.

`bias_variance_decomposition(predictions, targets)` takes these predictions, $(R, M)$, and the true values without noise, $(M,)$. With $\bar f_m$ as the mean prediction at point $m$ over all $R$ models, it returns three `float`:

$$\text{bias}^2 = \frac{1}{M} \sum_m (\bar f_m - t_m)^2, \qquad \text{variance} = \frac{1}{M} \sum_m \frac{1}{R} \sum_r (f_{rm} - \bar f_m)^2$$

and their sum.

### Example

A sine curve, 12 points, and noise. A line is too stiff, the degree 9 too flexible, and the degree 3 has the smallest sum.

```python
truth = lambda x: np.sin(2 * np.pi * x)
x, x_new = np.linspace(0, 1, 12), np.linspace(0, 1, 50)
for degree in (1, 3, 9):
    rng = np.random.default_rng(0)
    p = many_predictions(truth, x, 0.3, degree, x_new, 500, rng)
    print(degree, np.round(bias_variance_decomposition(p, truth(x_new)), 4))
```

```text output
1 [0.2215 0.0137 0.2352]
3 [0.0063 0.0252 0.0315]
9 [0.0003 0.1161 0.1163]
```

### Rules

- Draw all noise at once with `rng.normal(size=(repeats, N))`, and multiply it with `noise`. Row $r$ belongs to training set $r$.
- `truth` takes an array and returns one of the same shape.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: which mean is which?</summary>

$\bar f$ is a mean over models. The outer mean is over points. Which axis is which? With as many models as points, a wrong axis goes unnoticed.

</details>

<details>
<summary>Hint 2: the training sets</summary>

The inputs are the same for all sets. Only the outputs differ, by their noise. How many fits do you need?

</details>

## Theory

### Why the two add up to the whole error

Take one point with the true value $t$, and one of the models with the prediction $f$. Write its error as a part that all models share and a part of its own:

$$f - t = (\bar f - t) + (f - \bar f)$$

Square it, and take the mean over all models. The first part is the same for all of them. The mean of the second one is 0, by the definition of $\bar f$, so the mixed term vanishes:

$$\text{mean of } (f - t)^2 = (\bar f - t)^2 + \text{mean of } (f - \bar f)^2$$

This holds exactly, for any numbers. The sum that you return *is* the mean squared error against the truth, over all models and points.

Measured against new data with noise, one more part is added: the variance of the noise. No model can get below it.

## Explanation

More degrees lower the bias, since each polynomial contains those of lower degree. They raise the variance, since there are more coefficients for the noise to pull at. With these inputs, the variance at the training points is on average exactly $\sigma^2 (d + 1) / N$. The best degree lies where the sum is smallest, and that depends on how many data there are: with 1000 points, the degree 9 is no problem.

This tells what to do. If a model is poor on its own training data, it has too much bias: make it larger, or train longer. If it is good there and poor on new data, it has too much variance: get more data, make it smaller, or [punish large weights](regularized-linear-models-normal-equation). [Averaging many models](ensembles-bagging) lowers the variance and leaves the bias as it is.

In real life there is one training set, so the two parts cannot be told apart. One sees only the sum, in the error on held-out data.

For very large networks the picture is not complete. Beyond the point at which a model fits all data exactly, the error can fall [a second time](research-double-descent-min-norm).

## Afterwards

<details>
<summary>What are bias and variance of a learning method?</summary>

Bias is the error that remains in the mean over many training sets. Variance is how much the prediction changes from one training set to the next.

</details>

<details>
<summary>A model is good on its training data and poor on new data. Which of the two is large, and what helps?</summary>

The variance. More data, a smaller model, a penalty on the weights, or a mean of many models.

</details>

<details>
<summary>Why does the mean squared error split into exactly these two parts?</summary>

The deviations from the mean prediction add up to zero, so the mixed term in the square vanishes.

</details>
