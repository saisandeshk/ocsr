---
name: evaluation-classification-average-precision
title: How clean is the top of the list?
tags: [machine-learning, evaluation, imbalanced-data]
difficulty: Intermediate
---

## Statement

A model sorts 10,000 payments by how suspicious they are, and a person looks at them from the top. What matters is how clean the list is up there. The [area under the ROC curve](eval-auc-rank-statistic) hardly notices it: a hundred false alarms at the top are only 1% of all honest payments.

*Average precision* does. Go down the list. Each time you come across a real fraud, note the *precision* so far: which share of all that you have looked at was fraud? The mean of these notes is the average precision.

```text
place       1     2     3     4     5     6
fraud       x           x                 x
precision  1/1         2/3               3/6      mean 0.722
```

Write `average_precision(y_true, scores)`. `y_true` holds 0 and 1, and a higher score means more suspicious. Return a `float`.

Payments with the same score come at the same moment. Look at all of them, and then note the precision for each fraud among them.

### Example

The list above, and the same with the first two places tied.

```python
y = np.array([1, 0, 1, 0, 0, 1])
print(round(average_precision(y, np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4])), 3))
print(round(average_precision(y, np.array([0.9, 0.9, 0.7, 0.6, 0.5, 0.4])), 3))
```

```text output
0.722
0.556
```

### Rules

- Raise a `ValueError` if the lengths differ or if there is not a single 1.
- Neither array is changed.

### Hints

<details>
<summary>Hint 1: running sums</summary>

Sort by falling score. The running sum of the labels is the number of frauds so far, and the place in the list is the number of payments looked at.

</details>

<details>
<summary>Hint 2: equal scores</summary>

Only the last place of a run of equal scores counts. There, the precision is noted once for each fraud in the run. By how much has the running sum grown since the last such place?

</details>

## Theory

### What a coin would get

Without any knowledge, every place of the list holds a fraud with the same probability, the share of frauds in the data. So the average precision of a coin is this share: 0.01 if one payment in a hundred is a fraud. There is no fixed number such as the 0.5 of the AUC, and an average precision of 0.3 can be excellent. Always name the share along with it.

### The area under another curve

Draw the precision over the recall, the share of all frauds found so far. Each fraud moves the curve on by $\frac{1}{P}$ to the right, at the height of the precision there. So the mean of the notes is the area under this curve, as a staircase.

## Explanation

The solution multiplies the precision at the end of each run by the number of frauds in it, and divides by the number of all frauds.

Between the points, one must not draw straight lines, as in the ROC curve. Between two points of a precision-recall curve, the precision does not change evenly, and the area under the lines would be too large. Some older programs do that, and their numbers cannot be compared with others.

For ties, the order in which the payments happen to stand in the file must not play a role. A model that gives all of them the same score has to get the share of frauds, and not 1.0 because the frauds stood first.

`sklearn.metrics.average_precision_score` computes the same. In object detection, the *mAP* is the mean of this number over all kinds of objects.

## Afterwards

<details>
<summary>What is the average precision of a model that knows nothing?</summary>

The share of positives in the data. With one fraud in a hundred, 0.01.

</details>

<details>
<summary>When is average precision more telling than the AUC?</summary>

When positives are rare and one looks at the top of the list. The AUC counts false alarms as a share of all negatives, and a hundred of them hardly show there.

</details>
