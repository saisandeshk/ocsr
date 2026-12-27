---
name: ensembles-random-forest-majority-vote
title: The vote of the trees
tags: [machine-learning, ensembles, voting]
difficulty: Beginner
---

## Statement

[Bagging](ensembles-bagging) has grown a list of trees. For a new row, each tree says a label, and the forest answers with the one that comes up most often.

Write `random_forest_predict(trees, input)`. `input` has the shape $(M, D)$, one row for each of $M$ examples. Return the $M$ answers as an array of whole numbers. The starter brings `predict_tree(tree, input)` along, which returns the labels that one tree gives to all rows, $(M,)$.

```text
          row 0  row 1  row 2
tree A      0      2      1
tree B      0      1      2
tree C      1      2      1
          -----  -----  -----
forest      0      2      1
```

### Example

Three trees with one question each. Between their thresholds they disagree, and two outvote the third.

```python
def tree(threshold):
    below, above = ({"leaf": True, "prediction": label} for label in (0, 1))
    question = {"leaf": False, "feature": 0, "threshold": threshold}
    return question | {"left": below, "right": above}

trees = [tree(2.0), tree(3.0), tree(6.0)]
print(random_forest_predict(trees, np.array([[1.0], [2.5], [4.0], [9.0]])))
```

```text output
[0 0 1 1]
```

### Rules

- If several labels are equally frequent, the smallest of them wins.
- Labels are whole numbers, but not always 0, 1, 2 and so on. There may be labels such as 7 or -1.

### Hints

<details>
<summary>Hint 1: which way do you go through the table?</summary>

Asking all trees gives a table of the shape $(B, M)$ with one row for each of $B$ trees. The vote for one example is taken along a column.

</details>

<details>
<summary>Hint 2: who is most frequent</summary>

`np.unique` with `return_counts=True` returns the labels in rising order, and `argmax` returns the first of several largest counts. Together they already settle a draw.

</details>

<details>
<summary>Hint 3: without a loop over the rows</summary>

Collect all labels that come up anywhere. For each of them, count in every column how often it stands there. This gives a table (labels, $M$), and one `argmax` answers for all rows.

</details>

## Theory

### Why a crowd is wiser than its members

Say each tree is right with the probability 0.6, and no tree knows what the others say. Of 11 trees, the majority is then right with the probability 0.75, of 101 with 0.98, and of 1,001 almost always. This is Condorcet's jury theorem, from 1785.

It has two conditions. Each member must be right more often than wrong: with 0.4, the crowd becomes sure of the wrong answer. And their mistakes must not be the same ones. Trees that have learned from the same rows do make common mistakes, so a real forest gains less than this calculation promises.

## Explanation

The count for all labels at once, `(votes == labels[:, None, None]).sum(axis=1)`, compares the table of votes with each label and has the shape (labels, $M$). A loop over the rows with `np.unique` in it gives the same and is slower with many rows, because the loop runs in Python.

`np.bincount` on each column would also work, for labels from 0 on. With a label of -1, which some data use for "no", it stops with an error.

Scikit-learn does not count votes. It takes the mean of the shares of labels in the leaves over all trees, and answers with the largest. A tree whose leaf has 51 to 49 then has less to say than one with 99 to 1.

## Afterwards

<details>
<summary>What has to be true for a majority to be right more often than its members?</summary>

Each member is right more often than wrong, and their mistakes are not all the same ones.

</details>

<details>
<summary>All trees of a forest are equal. How much better than one tree is it?</summary>

Not at all. They make the same mistakes, and the vote repeats them.

</details>
