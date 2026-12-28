---
name: evaluation-classification-metrics
title: Hits and false alarms
tags: [machine-learning, evaluation, classification]
difficulty: Intermediate
---

## Statement

A test for a rare disease finds it in some people, misses it in others, and frightens some who are healthy. "95% right" says nothing about this: whoever calls everybody healthy is right 99% of the time. You need numbers that keep the kinds of mistakes apart.

Of all people, let TP be the sick who were found, FP the healthy who were called sick, and FN the sick who were missed.

- *Precision* is $\frac{TP}{TP + FP}$: if the test says sick, how often is it true?
- *Recall* is $\frac{TP}{TP + FN}$: how many of the sick does it find?
- *F1* is $\frac{2 \cdot P \cdot R}{P + R}$, a mean that is only high if both are.

Most models give a score and not an answer. Where you draw the line decides how many are found and how many false alarms there are. The *ROC curve* shows all lines at once: for each threshold, the share of the sick that is found (the true positive rate) over the share of the healthy that is alarmed (the false positive rate). The area under it, the *AUC*, is 1 for a perfect order and 0.5 for a coin.

Write three functions:

- `precision_recall_f1(labels, predictions)`, both $(N,)$ with 0 and 1, returns the three numbers as floats.
- `roc_curve(labels, scores)` returns `(fpr, tpr, thresholds)`. Someone counts as sick if the score is *at least* the threshold.
- `auc(fpr, tpr)` returns the area as a `float`, with straight lines between the points.

### Example

Five people, two of them sick. The sick have the scores 0.9 and 0.4.

```python
labels = np.array([1, 0, 1, 0, 0])
scores = np.array([0.9, 0.6, 0.4, 0.4, 0.1])
print(precision_recall_f1(labels, (scores >= 0.5).astype(int)))
fpr, tpr, thresholds = roc_curve(labels, scores)
print(thresholds, fpr.round(2), tpr, sep="\n")
print(round(auc(fpr, tpr), 3))
```

```text output
(0.5, 0.5, 0.5)
[inf 0.9 0.6 0.4 0.1]
[0.   0.   0.33 0.67 1.  ]
[0.  0.5 0.5 1.  1. ]
0.75
```

### Rules

- If a denominator is 0, the number is 0. A test that never says "sick" has a precision of 0 here.
- The thresholds are infinity, at which nobody is called sick, and then each different score once, from the highest to the lowest.
- If there are no sick at all, `tpr` is 0 everywhere, and if there are no healthy, `fpr` is.

### Hints

<details>
<summary>Hint 1: count with masks</summary>

`(predictions == 1) & (labels == 1)` marks the hits. The sum of a mask is the number of places where it holds. The two other counts need masks of their own.

</details>

<details>
<summary>Hint 2: every threshold</summary>

A loop over the thresholds that counts each time is fine. If you want it faster: sort by falling score. With each step down, one more person is called sick, and running sums know how many of them are.

</details>

<details>
<summary>Hint 3: equal scores</summary>

Two people with the same score are alarmed together, or not at all. There is no threshold between them, so they give one point on the curve and not two.

</details>

## Theory

### Precision and recall pull against each other

With a lower threshold, recall can only rise, because nobody who was found is lost. Precision usually falls, since those who come in have lower scores. Which of the two matters more is a question for the people who use the test. A missed cancer weighs more than a second examination, and a real e-mail in the spam folder weighs more than one advertisement in the inbox.

F1 is the *harmonic* mean. With a precision of 1.0 and a recall of 0.01, the ordinary mean would be 0.505, a passable grade. The harmonic one is 0.02.

### What the ROC curve does not see

Both axes are shares *within* a group, so the curve does not change if the healthy become ten times as many. This makes it good for comparing models and dangerous for rare cases. With 10 sick and 10,000 healthy people, a false positive rate of 1% looks excellent. It means 100 false alarms, and at most one alarm in eleven is right. Look at precision and recall in such cases.

## Explanation

In the solution, sorting once and two running sums replace the loop over thresholds. `np.flatnonzero(np.diff(...))` finds the last person of each run of equal scores. Only there does the curve have a point.

The area uses trapezoids. Between two points of the curve lie people with the same score, about whom the model cannot decide. The slanted line gives half a point for each such pair, which is the fair share of a coin.

`sklearn.metrics.roc_curve` leaves out points that lie on a straight line between their neighbors, unless you say `drop_intermediate=False`. The area is the same.

## Afterwards

<details>
<summary>What is the difference between precision and recall?</summary>

Precision looks at the alarms: how many of them are right? Recall looks at the real cases: how many of them were found?

</details>

<details>
<summary>Why is a good ROC curve no proof that a detector of rare cases is useful?</summary>

It shows the share of the healthy who are alarmed, not their number. With very many healthy people, 1% of them are more than all real cases together, and most alarms are false.

</details>

<details>
<summary>Why is F1 not the ordinary mean of precision and recall?</summary>

A useless test can have one of them at 1 and the other near 0. The ordinary mean would still be about one half, the harmonic mean is near 0.

</details>
