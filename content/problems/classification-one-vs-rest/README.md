---
name: classification-one-vs-rest
title: The class in the middle that gets lost (one-vs-rest)
tags: [machine-learning, classification, multiclass]
difficulty: Intermediate
---

## Statement

You have a method that tells two classes apart, and you have three. There are two ways to get along with it.

- *One-vs-rest*: for each class, train one model that separates it from all others together. A new point goes to the class whose model gives the largest score.
- *One-vs-one*: for each pair of classes, train one model on the rows of these two only. Each model votes, and the class with the most votes wins.

The first needs $K$ models and the second $K(K-1)/2$, so most people take the first. It has a hole that you will find.

`fit_line(X, t)` in the starter tells two classes apart. `t` is a boolean array, and the pair `(w, b)` that comes back gives the score $x \cdot w + b$, which should be positive where `t` is true. `X` is $(N, D)$, and `y` is $(N,)$ with the labels $0$ to $K - 1$.

- `one_vs_rest(X, y, X_new)` trains the $K$ models on `X` and `y`, and returns the class of each new row, $(M,)$.
- `one_vs_one(X, y, X_new)` does the same with all pairs.

### Example

Three heaps of 50 points. In a triangle, both ways work. In a row, the model "middle or not" would need *two* borders, and a line has only one. Count how often each class is chosen.

```python
rng = np.random.default_rng(0)
y = np.repeat([0, 1, 2], 50)
for centers in ([[-4, 0], [0, 4], [4, 0]], [[-4, 0], [0, 0], [4, 0]]):
    X = np.array(centers)[y] + rng.normal(size=(150, 2))
    for way in (one_vs_rest, one_vs_one):
        answers = way(X, y, X)
        print(np.bincount(answers, minlength=3), (answers == y).mean().round(2))
```

```text output
[51 50 49] 0.99
[50 50 50] 1.0
[69 19 62] 0.79
[52 46 52] 0.97
```

### Rules

- Every label from $0$ to $K - 1$ comes up in `y`, and $K \ge 2$.
- In a duel between $i < j$, the model is trained with `t` true for class $j$. A score above 0 is a vote for $j$, and any other one for $i$.
- If several classes have the same score or the same number of votes, the smallest wins.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: one column for each class</summary>

For one-vs-rest, build a table $(M, K)$ with the scores of model $k$ in column $k$. For one-vs-one, build one of the same shape for the votes, and begin with zeros. How do you get from such a table to the answers?

</details>

<details>
<summary>Hint 2: the rows of two classes</summary>

`both = (y == i) | (y == j)` picks the rows for the duel. The labels for `fit_line` have to be picked in the same way.

</details>

## Theory

### Why the middle one loses

Three classes stand in a row, at $-4$, $0$ and $4$. The model for the right class gives large scores on the right and small ones on the left. For the left class it is the other way around. For the middle class, "yes" stands in the middle and "no" on both sides. The best straight line through that is flat: the model says "one in three" to everybody.

The scores of the left and the right model cross in the middle, and there all three are equal. To the left of this place, the left model is ahead, to the right the right one. The middle class wins hardly anywhere, and where it does, it owes this to accidents of the sample.

In the duels, the middle class is a neighbor with one border each time, and it wins both.

## Explanation

Nothing in the data is difficult here. The classes lie far apart, and a [softmax model](classification-softmax-cce), which trains all scores *together*, separates them as well as the duels do. It can afford a flat score for the middle class, because it can choose at the same time how steep the two others are. One-vs-rest asks three questions that know nothing of each other, and then compares answers that were never made to be compared.

The scorer matters. Here it is the line with the smallest squared error, which is what `RidgeClassifier` in scikit-learn uses, and that one does lose the middle class. With logistic regression as the scorer, the effect is milder: its curves bend, and the middle class keeps a part of its region. A support vector machine lies between them.

The usual advice is: softmax if the model allows it, one-vs-one if the training time grows fast with the number of rows, as for kernel machines (`SVC` does that), and one-vs-rest if there are thousands of classes. In many dimensions, classes seldom stand in a row, and it works well.

## Afterwards

<details>
<summary>When does one-vs-rest with straight lines lose a class?</summary>

When the class lies between others. No single line can separate it from what lies on both sides, so its score is flat and never the largest.

</details>

<details>
<summary>How many models do one-vs-rest and one-vs-one need for ten classes?</summary>

10 and 45. Each of the 45 is trained on the rows of two classes only.

</details>

<details>
<summary>What does softmax do differently from one-vs-rest?</summary>

It trains the scores of all classes together, so that the largest one is right. In one-vs-rest, each score is trained alone.

</details>
