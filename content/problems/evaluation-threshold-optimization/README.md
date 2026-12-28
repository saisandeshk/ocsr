---
name: evaluation-threshold-optimization
title: Where to draw the line
tags: [machine-learning, evaluation, imbalanced-data]
difficulty: Beginner
---

## Statement

A model gives each payment a score, and at some point somebody has to decide: from here on, we call it a fraud. If nothing else is said, the line is at 0.5. For rare cases this is often useless, since hardly any score gets that high. The line is a choice like any other, and you can look for the best one.

Write two functions.

`f1_metric(labels, predictions)` returns the F1 of the predictions. The starter brings `precision_recall_f1(labels, predictions)` along, which returns precision, recall and F1.

`optimize_threshold(labels, scores, metric_fn=f1_metric)` tries every different score as a threshold. An example counts as a 1 if its score is at least the threshold. Return `(threshold, value)` for the one at which `metric_fn(labels, predictions)` is largest, both as floats. `metric_fn` can be any function that makes a number from labels and predictions.

### Example

Eight payments, two of them frauds, and scores that are all below 0.5.

```python
labels = np.array([0, 0, 0, 1, 0, 0, 1, 0])
scores = np.array([0.02, 0.05, 0.08, 0.31, 0.12, 0.04, 0.22, 0.25])
print(f1_metric(labels, (scores >= 0.5).astype(int)))
print(optimize_threshold(labels, scores))

def right(labels, predictions):
    return np.mean(labels == predictions)

print(optimize_threshold(labels, scores, right))
```

```text output
0.0
(0.22, 0.8)
(0.22, 0.875)
```

### Rules

- If several thresholds are equally good, take the lowest.
- The value can be negative, for instance if the function returns minus a cost.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: which thresholds are enough?</summary>

Between two neighboring scores, moving the line changes nothing. So the scores themselves are all the thresholds that you need.

</details>

<details>
<summary>Hint 2: where to begin</summary>

If the best value so far starts at 0, a function that only returns negative numbers never gets better. What is lower than everything?

</details>

## Theory

### The line belongs to the use, not to the model

Training makes the scores good. Where to act is another question, and its answer changes with the price of a mistake, with the number of people who can follow up, and with how frequent the cases are. If you know the [costs](evaluation-cost-sensitive-error) and trust the probabilities, you can work the line out. If not, you search for it, as here.

### On which data?

The best line on the training data is too good to be true: the model knows these rows, and its scores for them are further apart than for new ones. On the test data it is also wrong to search, because then the test result has taken part in the choice, and is too good as well. So one needs a third set, the validation data. There the line is chosen, and then it is left as it is.

With few positives, the best line depends on two or three of them. If the values are nearly the same over a wide stretch, choose one in the middle of it and not the peak.

## Explanation

The strict comparison `value > best` keeps the first of several equal ones, and `np.unique` sorts upwards, so that the lowest threshold wins.

For F1, one could do it in a single pass with running sums, as for the [ROC curve](evaluation-classification-metrics). With a function that somebody passes in, this is not possible, because nothing is known about it. The search is slower and works for everything.

In scikit-learn, `TunedThresholdClassifierCV` puts this search around a model and does it with cross-validation.

## Afterwards

<details>
<summary>Why is 0.5 often a bad threshold for a rare class?</summary>

The scores of rare cases seldom get that high, and nearly all of them are missed. Where the line should be depends on what the mistakes cost.

</details>

<details>
<summary>On which data do you choose a threshold?</summary>

On validation data, which were used neither for training nor for the final test.

</details>
