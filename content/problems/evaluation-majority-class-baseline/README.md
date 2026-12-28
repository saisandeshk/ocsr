---
name: evaluation-majority-class-baseline
title: How good is doing nothing?
tags: [machine-learning, evaluation, baselines]
difficulty: Beginner
---

## Statement

"The model is right in 94% of all cases." Before you are pleased, ask what somebody would reach who has not looked at the data at all. If 95% of the cases are a no, whoever always says no is right in 95%, and the model is worse than nothing.

Write `baselines(y_train, y_test)`. It returns a dict with what three people reach on the test labels who know only how frequent each class was in training:

| key | what they do |
| --- | --- |
| `"majority"` | always say the most frequent class. The share of right answers. |
| `"dice"` | draw the class at random, as often as it came up in training. The share of right answers *on average*, without actually drawing. |
| `"log_loss"` | announce the training shares as probabilities, every time. The mean of $-\ln$ of the probability that they gave to the true class. |

### Example

Nine in ten are a 0. Drawing at random is right in $0.9 \cdot 0.9 + 0.1 \cdot 0.1$ of the cases, which is worse than always saying 0.

```python
train = np.array([0] * 90 + [1] * 10)
test = np.array([0] * 45 + [1] * 5)
for name, value in baselines(train, test).items():
    print(name, round(value, 3))
```

```text output
majority 0.9
dice 0.82
log_loss 0.325
```

### Rules

- The most frequent class is that of the *training* labels, and among equally frequent ones the smallest.
- The two sets can have different shares. A class in the test that did not come up in training had a share of 0. For the logarithm, take a share below $10^{-12}$ as $10^{-12}$.
- All three values are floats. An empty training or test set raises a `ValueError`.

### Hints

<details>
<summary>Hint 1: the share of each class</summary>

`np.unique` with `return_counts=True` gives the classes and how often they come up. A dict from class to share is handy, because it can answer with 0 for a class that it does not know.

</details>

<details>
<summary>Hint 2: the average without drawing</summary>

For a single test case with the true class $c$, how likely is it that a drawn class is $c$? Then take the mean over all test cases.

</details>

## Theory

### Three yardsticks for three measures

Each measure needs its own opponent. For the share of right answers it is the majority. For the cross-entropy it is announcing the shares, and its value is the *entropy* of the classes if both sets have the same shares. For the AUC it is 0.5, whatever the shares are.

Drawing at random never beats the majority. With shares $p_1, p_2, \dots$ it is right in $\sum p_k^2$ of the cases, which is a mean of the $p_k$ and so at most the largest of them.

### The second baseline

After "nothing" comes "the simplest thing that somebody would do anyway": the rule that is in use now, last week's value, a single question about a single column. If a large model beats this by one point, one should ask whether the point is worth the trouble. In many projects the answer was no, and they found out after a year.

## Explanation

The classes and shares come from the training labels only. The people in the table have not seen the test.

For the `"dice"`, the mean of the training share of each test label is exact, and it needs no random numbers. An average that can be computed should not be simulated.

A class that is missing in training costs the third person $-\ln 10^{-12} = 27.6$ for each case. That is the price of having said "impossible" with certainty. It is why one adds a little to every count before turning counts into probabilities.

`sklearn.dummy.DummyClassifier` offers the three as `strategy="most_frequent"`, `"stratified"` and `"prior"`.

## Afterwards

<details>
<summary>What do you compare an accuracy of 94% with?</summary>

With the share of the most frequent class. If that is 95%, the model is worse than always saying the same.

</details>

<details>
<summary>What does somebody reach who guesses at random, with the right frequencies?</summary>

The sum of the squared shares. This is never more than the share of the most frequent class.

</details>
