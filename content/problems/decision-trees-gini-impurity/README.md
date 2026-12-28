---
name: decision-trees-gini-impurity
title: How mixed is a group?
tags: [machine-learning, decision-trees]
difficulty: Beginner
---

## Statement

A decision tree asks one question after the other, such as "is the income above 40,000?". Each question divides the people in front of it into two groups. A good question leaves groups in which nearly everybody has the same label: all pay their loan back, or none does. To compare questions, the tree needs a number that says how mixed a group is.

The *Gini impurity* is such a number. Draw one member of the group at random, look at the label, put it back, and draw again. The Gini impurity is the probability that the two labels differ. If $p_k$ is the share of the members with the label $k$, it is

$$1 - \sum_k p_k^2$$

Write `gini_impurity(labels)`. `labels` is an array of the shape $(N,)$ with one label for each member. Return a `float`.

### Example

A pure group, one in four who is different, and a group that is half and half.

```python
print(gini_impurity(np.array([1, 1, 1, 1])))
print(gini_impurity(np.array([1, 1, 1, 0])))
print(gini_impurity(np.array(["cat", "dog", "cat", "dog"])))
```

```text output
0.0
0.375
0.5
```

### Rules

- Labels can be any whole numbers or words. They need not begin at 0, and there can be gaps between them.
- An empty group has the impurity 0.

### Hints

<details>
<summary>Hint 1: how many of each</summary>

You need the number of members for each label that comes up, whatever the labels are. `np.unique` finds the labels. It has an argument that makes it count them as well.

</details>

<details>
<summary>Hint 2: from counts to shares</summary>

Divide the counts by the number of members, not by the number of labels. What would this step do with an empty group?

</details>

## Theory

### Where the formula comes from

The first draw gives the label $k$ with the probability $p_k$, and so does the second. Both give $k$ with $p_k \cdot p_k$. Added up over all labels, $\sum_k p_k^2$ is the probability that the two agree. What is missing to 1 is the probability that they differ.

A pure group has $1 - 1^2 = 0$. The most mixed group with $K$ labels has each of them equally often, and then the impurity is $1 - K \cdot \frac{1}{K^2} = 1 - \frac{1}{K}$: one half for two labels, two thirds for three.

### Why not count the mistakes?

One could also ask how many members are not of the most frequent label. This number misses progress. Take 40 members of one kind and 40 of the other. One question gives groups with 30 and 10, and with 10 and 30. Another gives 20 and 40, and 20 and 0. Both leave 20 mistakes in 80. But the second one has made a group that is finished. The Gini impurity sees it: weighted by size, it falls from 0.5 to 0.375 with the first question, and to 0.333 with the second.

## Explanation

`np.unique(labels, return_counts=True)` sorts the labels and counts the runs of equal ones, so it works for numbers and words alike. `np.bincount` is faster, but it needs whole numbers from 0 on, and a label such as 900,000 makes it build an array of that length.

The empty group is a case of its own, since the shares would be 0 divided by 0. A tree meets it when a question sends everybody to one side.

Scikit-learn offers `criterion="gini"`, which is what it takes when nothing is said, and `criterion="entropy"`, which uses $-\sum_k p_k \log p_k$. Both are 0 for a pure group and largest for an even mix, and the trees they give are mostly the same.

## Afterwards

<details>
<summary>What does a Gini impurity of 0.5 tell you about a group with two labels?</summary>

Both labels are equally frequent. More mixed than that is not possible with two labels.

</details>

<details>
<summary>What is the Gini impurity in words, without a formula?</summary>

The probability that two members, drawn at random one after the other, with the first one put back, have different labels.

</details>
