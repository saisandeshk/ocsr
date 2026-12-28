---
name: evaluation-classification-micro-macro-f1
title: Does every row count, or every class? (micro, macro, balanced)
tags: [evaluation, classification, imbalanced-data]
difficulty: Intermediate
---

## Statement

A model sorts pictures into cats, dogs and birds, and of 100 pictures 94 are cats. How good is it? For each class one can compute [precision, recall and F1](evaluation-classification-metrics). To get one number, one has to average, and there are two ways. If every *row* counts the same, the cats decide everything. If every *class* counts the same, two birds weigh as much as 94 cats. Both have their place, and a report that says only "F1" has left out the most important word.

For class $k$, let $TP_k$ be the rows of class $k$ that were called $k$, $FP_k$ the others that were called $k$, and $FN_k$ the rows of class $k$ that were called something else.

$$F1_k = \frac{2\, TP_k}{2\, TP_k + FP_k + FN_k}, \qquad \text{recall}_k = \frac{TP_k}{TP_k + FN_k}$$

Write `averages(y_true, y_pred)`, for two arrays $(N,)$ with labels of any kind. It returns a dict of four floats:

| key | |
| --- | --- |
| `"micro"` | F1 from the counts of all classes added up: $\frac{2 \sum TP_k}{2 \sum TP_k + \sum FP_k + \sum FN_k}$ |
| `"macro"` | the mean of the $F1_k$ |
| `"weighted"` | the mean of the $F1_k$, each weighted by the number of true rows of its class |
| `"balanced"` | the mean of the $\text{recall}_k$: the *balanced accuracy* |

### Example

The lazy model says "cat" to everything. The other one tries, and makes more mistakes.

```python
truth = np.array(["cat"] * 94 + ["dog"] * 4 + ["bird"] * 2)
lazy = np.array(["cat"] * 100)
tries = truth.copy()
tries[:12] = "dog"
tries[94] = "cat"
for name, answers in (("lazy", lazy), ("tries", tries)):
    print(name, {k: round(v, 2) for k, v in averages(truth, answers).items()})
```

```text output
lazy {'micro': 0.94, 'macro': 0.32, 'weighted': 0.91, 'balanced': 0.33}
tries {'micro': 0.87, 'macro': 0.75, 'weighted': 0.9, 'balanced': 0.87}
```

### Rules

- For the first three, a class counts if it occurs in `y_true` *or* in `y_pred`. Its F1 is 0 if it was never hit.
- For `"balanced"`, only classes that occur in `y_true` count.
- The arrays have at least one row and the same length.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: three counts for each class</summary>

`classes = np.union1d(y_true, y_pred)` holds all labels. `y_true == classes[:, None]` is a table with a row for each class. How do you get the three counts from this one and its twin for `y_pred`?

</details>

<details>
<summary>Hint 2: what micro turns out to be</summary>

Each wrong answer is a false alarm for one class and a miss for another. So the sum of all $FP$ is the sum of all $FN$, namely the number of mistakes. What is left of the formula?

</details>

## Theory

### Micro F1 is the accuracy

Let $E$ be the number of wrong rows. Each of them is counted once in $\sum FP$ and once in $\sum FN$, and $\sum TP = N - E$. So

$$\text{micro} = \frac{2(N - E)}{2(N - E) + 2E} = \frac{N - E}{N}$$

With exactly one label per row, "micro F1" is a distinguished name for the share of right answers. It is something of its own only if a row can have [several labels](evaluation-classification-hamming-loss) or none.

### Balanced accuracy and guessing

Whoever says the same to everything has the recall 1 in one class and 0 in all others. With $K$ classes, that gives $1/K$, whatever the shares are. So the balanced accuracy has a fixed point for "has learned nothing", which the ordinary accuracy does not have.

## Explanation

The lazy model wins by micro and by weighted, and loses by far in the two others. Which one is right depends on what a bird is worth to you. If each picture brings the same money, count rows. If the birds are the reason for the whole project, count classes.

"Weighted" sounds like a fair middle, and it is close to counting rows. If a report uses it for a rare class, ask for the scores of each class.

Macro has a weakness, too. With three classes and two birds in the test, each bird moves the balanced accuracy by 17 points. The number trembles, and a difference between two models may be one single picture. Say how many rows the rarest class has.

In scikit-learn these are `f1_score(..., average="micro")` and so on, and `balanced_accuracy_score`. The default, `average="binary"`, is another number again: the F1 of class 1 alone.

## Afterwards

<details>
<summary>What is micro F1 if each row has exactly one label?</summary>

The ordinary accuracy.

</details>

<details>
<summary>What does macro F1 do with a class of two rows?</summary>

It counts as much as one of a thousand rows. That makes rare classes visible, and the number shaky.

</details>

<details>
<summary>Which balanced accuracy does a model have that always gives the same answer?</summary>

One divided by the number of classes.

</details>
