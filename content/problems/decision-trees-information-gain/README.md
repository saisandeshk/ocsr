---
name: decision-trees-information-gain
title: What a question is worth
tags: [machine-learning, decision-trees]
difficulty: Beginner
---

## Statement

A decision tree has many questions to choose from, and each of them divides the group into two. With the [Gini impurity](decision-trees-gini-impurity) it can say how mixed a group is. The value of a question is how much less mixed its members are afterwards.

Write `information_gain(parent_labels, left_labels, right_labels)`. It returns the impurity before the question, minus the mean impurity after it. A group of 90 counts more in this mean than one of 10, so each group is weighted by its share of the members:

$$\text{gain} = G(\text{parent}) - \left(\frac{N_\text{left}}{N}\, G(\text{left}) + \frac{N_\text{right}}{N}\, G(\text{right})\right)$$

Every member of the parent is in exactly one of the two groups. The starter brings `gini_impurity(labels)` along.

### Example

Eight people, two of them with the label 1. The first question finds these two. The second one leaves them where they were, one in each half.

```python
parent = np.array([0, 0, 0, 0, 0, 0, 1, 1])
print(information_gain(parent, parent[:6], parent[6:]))
print(information_gain(parent, np.array([0, 0, 0, 1]), np.array([0, 0, 0, 1])))
```

```text output
0.375
0.0
```

### Rules

- One of the groups can be empty. Then the question has changed nothing, and the gain is 0.
- Return a `float`.

### Hints

<details>
<summary>Hint 1: the two weights</summary>

They add up to 1. What are they in the first line of the example, for 6 and 2 members?

</details>

<details>
<summary>Hint 2: the empty group</summary>

`gini_impurity` of an empty group is 0, and its weight is 0 as well. Do you need a case of its own?

</details>

## Theory

### Why each group is weighted

Take 100 members with an impurity of 0.5. A question splits off one single member, which is pure, and leaves 99 that are as mixed as before. The plain mean of the two groups would be about 0.25, a great success. But 99 out of 100 stand where they stood. With weights, the mean is about 0.495, and the gain almost nothing.

### Why the gain is never below 0

Draw the impurity for two labels as a curve over the share $p$ of the label 1: $1 - p^2 - (1-p)^2 = 2p(1-p)$. It is an arch, 0 at both ends and highest in the middle.

The share in the parent is the weighted mean of the shares in the two groups. On an arch, the value at a mean is never below the mean of the values. So asking cannot do harm. The gain is 0 exactly when both groups have the same shares as the parent.

## Explanation

The function needs no special case for an empty group, because its weight is 0. The weights come from the sizes of the groups and not from their impurities, and a mean without weights is the usual mistake here. It passes every test in which both halves have the same size.

The name belongs to a relative of this measure. With the entropy in place of the Gini impurity, the difference is the information, in bits or nats, that the answer to the question carries about the label. With the Gini impurity, one speaks more precisely of the *decrease in impurity*.

## Afterwards

<details>
<summary>How do you put a number on what a question is worth to a decision tree?</summary>

The impurity before it, minus the mean of the impurities of the two groups after it, each weighted by its share of the members.

</details>

<details>
<summary>Why do the groups have to be weighted by their size?</summary>

A question that splits off one pure member would look excellent in a plain mean, although nearly everybody is as mixed as before.

</details>

<details>
<summary>When is the gain 0?</summary>

When both groups have the same shares of the labels as the group before the question. It is never below 0.

</details>
