---
name: instance-based-probabilistic-nearest-centroid
title: One point stands for the whole class (nearest centroid)
tags: [classification, online-learning]
difficulty: Beginner
---

## Statement

A camera in a shop shall recognize a new product from five pictures. Training a network again takes hours. There is a shorter way: a network that exists already turns each picture into a row of numbers, and for the product one keeps the *mean* of its five rows, its centroid. A new picture belongs to the product with the nearest centroid. Learning is adding up.

Write a class `NearestCentroid`.

- `learn(X, labels)` takes $N$ rows, $(N, D)$, and a list of their labels, texts or numbers. It can be called as often as one likes, with one row or a thousand, and with labels that have never come up before. The rows are *not* kept: for each class, remember only how many there were and what they add up to.
- `centroid(label)` returns the mean of all rows of this class so far, $(D,)$.
- `predict(X)` returns a list with the label of the nearest centroid for each of the $M$ rows. The distance is the usual one, the root of the summed squares.

### Example

First two products, and later a third one that nobody has mentioned before. At the end, a class for which the idea fails: "tea" is sold in two boxes that look very different, and the mean of both looks like neither.

```python
shop = NearestCentroid()
shop.learn(np.array([[0.0, 0.0], [0.0, 2.0], [6.0, 1.0]]), ["salt", "salt", "rice"])
new = np.array([[1.0, 1.0], [5.0, 0.0], [5.0, 9.0]])
print(shop.predict(new))
shop.learn(np.array([[5.0, 8.0]]), ["soap"])
print(shop.predict(new), shop.centroid("salt"))
shop.learn(np.array([[-9.0, 1.0], [11.0, 1.0]]), ["tea", "tea"])
print(shop.centroid("tea"), shop.predict(np.array([[-9.0, 1.0], [1.0, 1.0]])))
```

```text output
['salt', 'rice', 'rice']
['salt', 'rice', 'soap'] [0. 1.]
[1. 1.] ['salt', 'tea']
```

### Rules

- If several centroids are equally far away, the class that was learned first wins.
- Before `predict` is called, at least one row was learned. `centroid` is only asked for classes that exist.
- `centroid` returns a new array, and whoever changes it changes nothing in the model.
- The arrays that are passed in stay as they are.

### Hints

<details>
<summary>Hint 1: a mean that can grow</summary>

A mean alone cannot take in another row, because it does not know how many it stands for. Which two things together can?

</details>

<details>
<summary>Hint 2: all distances at once</summary>

With the centroids in an array $C$, $(K, D)$, `X[:, None] - C` has the shape $(M, K, D)$. A dictionary keeps its keys in the order in which they came, and `argmin` returns the first of several equal ones.

</details>

## Theory

### Which borders this makes

The points that are equally far from two centers lie on a straight line, at a right angle to the connection and through its middle. So every border is straight, and it always lies halfway, no matter how wide each class is or how many rows it has. If one class is spread out and the other is compact, halfway is the wrong place. [LDA](classification-lda) corrects this for slanted clouds, and [Gaussian naive Bayes](instance-based-probabilistic-gaussian-naive-bayes) for clouds of different widths.

## Explanation

Two numbers per class and column are enough for any amount of data, and the result does not depend on the order or on the size of the portions. This is what makes the method useful where [nearest neighbors](problem-57-knn-classification) would have to keep and search everything.

It works as well as the columns do. On raw pixels it is poor, because the mean of many pictures of dogs is a brown cloud. On the output of a good network, in which each class has become one compact heap, it is hard to beat with few examples. Under the name *prototypical networks*, one trains networks for exactly this purpose.

The tea shows the limit. Its centroid lies at (1, 1), far from both kinds of boxes and right beside the salt. So a box of tea at (-9, 1), one that was learned, is taken for salt, and whatever stands beside the salt is taken for tea. A class that consists of several heaps needs several points, and [LVQ](lvq1-prototype-update) moves them to where they are needed.

## Afterwards

<details>
<summary>What must be remembered for each class so that new rows can be learned later?</summary>

The sum of its rows and their number. The mean alone does not say how many rows it stands for.

</details>

<details>
<summary>For which kind of class does the nearest centroid fail?</summary>

For one that consists of several separate heaps. Its mean lies between them, where none of its rows is.

</details>

<details>
<summary>Why does this simple method work well behind a trained network?</summary>

The network has turned each class into one compact heap, and a heap is well described by its middle.

</details>
