---
name: evaluation-calibration
title: Does 80% mean 80%? (calibration)
tags: [machine-learning, evaluation, probability]
difficulty: Intermediate
---

## Statement

Of all the cases in which a model says "80%", about 80% should turn out to be true. A model for which this holds at every number is *calibrated*. Many are not: they sort the cases well and still say 95% where 70% would be right. Whoever makes decisions with the numbers pays for that.

To check it, put the cases into bins by their predicted probability, such as 0.0 to 0.1, 0.1 to 0.2 and so on, and compare two numbers in each bin: the mean of what the model said, and the share of cases that came true.

Write two functions.

`reliability_diagram(labels, probabilities, n_bins=10)` returns three arrays of the length `n_bins`: the mean predicted probability in each bin, the share of ones in it, and the number of cases. An empty bin has 0 in all three.

`expected_calibration_error(labels, probabilities, n_bins=10)` returns one number as a `float`: the mean distance between the first two, with each bin weighted by its share of all cases.

### Example

Two bins. In the lower one the model says 0.15 on average and it happens in half of the cases. In the upper one it says 0.85, and it always happens.

```python
labels = np.array([0, 1, 1, 1, 1, 1])
said = np.array([0.1, 0.2, 0.8, 0.9, 0.8, 0.9])
print(*reliability_diagram(labels, said, n_bins=2))
print(round(expected_calibration_error(labels, said, n_bins=2), 3))
```

```text output
[0.15 0.85] [0.5 1. ] [2 4]
0.217
```

### Rules

- The bins have equal width. A probability on a border belongs to the upper bin: with ten bins, 0.3 is in the one from 0.3 to 0.4. The 1 belongs to the last bin.
- An empty bin leads to no warning and no `nan`.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: the number of the bin</summary>

With `n_bins` bins of equal width, a probability times `n_bins`, rounded down, is the number of its bin. For which probability is this one too many?

</details>

<details>
<summary>Hint 2: sums for each bin</summary>

`np.bincount(bins, weights=values, minlength=n_bins)` adds up the values for each bin, and without weights it counts.

</details>

<details>
<summary>Hint 3: dividing by 0</summary>

In an empty bin the sum is 0 as well. If you divide by 1 there in place of 0, the result is the one that is asked for.

</details>

## Theory

### Order and size are two things

Take a good model and replace every probability $p$ by $p^2$. It still sorts all cases in the same way, so its [AUC](eval-auc-rank-statistic) is the same as before. But where it was right with 0.8, it now says 0.64. The calibration has gone, and no measure that looks at the order will notice.

It also works the other way round. Always saying the share of ones, for every case, is perfectly calibrated and tells nobody anything. So one needs both: a measure for the order and one for the size.

### How to repair it

Since the order is right, it is enough to bend the scale. *Platt scaling* fits a logistic regression with a single feature, the score of the model, on data that were set aside. For neural networks, *temperature scaling* divides all scores by one number. *Isotonic regression* fits any curve that only rises, and needs more data for it. None of the three changes who comes before whom.

## Explanation

The mean of what was said in a bin is not the middle of the bin. In the bin from 0.8 to 1.0, a model may say 0.99 almost every time. Comparing with 0.9 would find a mistake that is not there.

The expected calibration error depends on the bins. With more of them there are fewer cases in each, and chance alone creates distances: even a perfectly calibrated model does not get 0. So compare models only with the same number of bins and about the same number of cases, and look at the three arrays before you trust the one number.

`sklearn.calibration.calibration_curve` returns the first two arrays, without the empty bins. Deep networks are often too sure of themselves. Large boosted trees and naive Bayes too, while forests tend to avoid the ends, since a mean of many trees rarely comes near 0 or 1.

## Afterwards

<details>
<summary>What does it mean that a model is calibrated?</summary>

Of all cases to which it gives the probability p, about a share of p comes true, for every p.

</details>

<details>
<summary>Can a model with an AUC of 0.95 be badly calibrated?</summary>

Yes. The AUC looks only at the order of the cases. If all probabilities are squared, it stays the same, and the numbers are wrong.

</details>

<details>
<summary>A model sorts well but its probabilities are off. What can you do without training it again?</summary>

Bend the scale with data that were set aside: a logistic regression on its scores, a temperature, or an isotonic regression. The order stays.

</details>
