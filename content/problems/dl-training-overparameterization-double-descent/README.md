---
name: dl-training-overparameterization-double-descent
title: It gets worse, and then better again
tags: [generalization, linear-algebra, experiments]
difficulty: Intermediate
---

## Statement

A model with as many weights as there are examples can fit every one of them exactly, also the errors in them. On new data, it is terrible. That is what every textbook says, and it is true. What few people looked at for a long time is what happens *beyond* this point. With still more weights, the model gets better again, and in the end better than any small one. Large networks live there. You can see it with a computer in a second.

The model has one hidden layer with random weights that are never trained: $h(x) = \max(xW, 0)$, with $W$ of the shape $(d, \text{width})$. Only the output weights $a$, $(\text{width},)$, are fitted, so that $h(X)\,a$ comes as close as possible to $y$. If several $a$ are equally good, the *shortest* one is taken. `np.linalg.lstsq` does exactly that.

- `errors(W, X, y, X_new, y_new)` fits $a$ to the examples $X$ $(n, d)$ and $y$ $(n,)$, and returns the pair of the mean squared errors on them and on the new ones.
- `curve(widths, trials, make_data, d)` returns the *median* of both errors over so many trials for each width, as an array $(\text{number of widths}, 2)$. For trial $s$, take `rng = np.random.default_rng(s)`, get the data from `make_data(rng)`, which returns `X, y, X_new, y_new`, and then draw $W$ as `rng.normal(size=(d, width)) / np.sqrt(d)`. Start a new `rng` for every pair of width and trial.
- `worst_width(widths, result)` returns the width with the largest error on new data.

### Example

Forty noisy examples of a linear rule in ten dimensions.

```python
def make_data(rng, n=40, d=10):
    rule = rng.normal(size=d) / np.sqrt(d)
    X, X_new = rng.normal(size=(n, d)), rng.normal(size=(500, d))
    return X, X @ rule + 0.3 * rng.normal(size=n), X_new, X_new @ rule

widths = [5, 20, 30, 40, 50, 80, 200, 1000]
result = curve(widths, trials=40, make_data=make_data, d=10)
for width, (seen, new) in zip(widths, result):
    print(f"{width:5} weights:  seen {seen:.3f}  new {new:6.3f}")
print(worst_width(widths, result))
```

```text output
    5 weights:  seen 0.714  new  0.808
   20 weights:  seen 0.127  new  0.465
   30 weights:  seen 0.040  new  0.750
   40 weights:  seen 0.000  new 23.520
   50 weights:  seen 0.000  new  0.708
   80 weights:  seen 0.000  new  0.330
  200 weights:  seen 0.000  new  0.163
 1000 weights:  seen 0.000  new  0.134
40
```

### Rules

- `errors` returns two floats. A fit that is exact has an error of about $10^{-25}$, and that is fine.
- `widths` has at least one entry. If several are equally bad, the first one counts.

### Hints

<details>
<summary>Hint 1: what is fitted, and to what</summary>

First compute the hidden layer for the examples, $(n, \text{width})$. This is the matrix for `np.linalg.lstsq`, whose first result is $a$. The new examples go through the same $W$.

</details>

<details>
<summary>Hint 2: a median of pairs</summary>

Collect the pairs of all trials in an array $(\text{trials}, 2)$. `np.median` with `axis=0` keeps the two columns apart.

</details>

## Theory

### Why the peak is where it is

With fewer weights than examples, the fit has to compromise, and the errors in the data partly cancel. With exactly as many, there is a single $a$ that hits every example, and it has to be taken however wild it is. Two similar examples with different errors can only be hit with enormous weights of opposite sign. Between the examples, the curve swings far away.

### Why it falls again

With more weights than examples, there are infinitely many $a$ that hit all of them. Among so many, there are calm ones, and the [shortest](research-double-descent-min-norm) is one of these. The more weights there are, the more choice, and the shorter the shortest one. So the model still learns the errors by heart, but it does so with small weights that disturb little elsewhere.

This is what gradient descent finds too when it starts at 0. Nobody has to ask for the shortest solution. It comes with the method.

## Explanation

The median is taken because at the peak, a few trials are extremely bad and would rule the mean.

In practice, the peak is rarely seen. A little [weight decay](dl-training-adamw-decoupled-weight-decay) or stopping early flattens it. It is worth knowing because of the conclusion that people drew from the left half of the curve alone: that a model must not have more weights than there are examples. GPT-3 had 175 billion.

The peak also explains a strange observation. At the width of 40, *more* examples can make a model worse: with 39 of them, it is beyond the peak, and with 40 on top of it.

## Afterwards

<details>
<summary>What is double descent?</summary>

The error on new data falls with the size of the model, rises to a peak where the model can barely fit all examples, and falls again beyond that.

</details>

<details>
<summary>Why can a model with far more weights than examples be good on new data?</summary>

Many weights allow many exact fits, and the training picks one with small weights. Such a fit is calm between the examples.

</details>
