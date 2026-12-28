---
name: lvq1-prototype-update
title: Prototypes that move toward friends and away from others (LVQ)
tags: [clustering, classification, online-learning]
difficulty: Intermediate
---

## Statement

If each class is [one heap](instance-based-probabilistic-nearest-centroid), its mean can stand for it. If a class consists of several heaps, it needs several representatives, and nobody says where to put them. *Learning vector quantization* lets them find their places. Each prototype has a label. For each training row, only the *nearest* prototype moves:

- If it has the label of the row, it moves toward the row, by the share $\eta$ of the distance.
- If it has another label, it moves *away* from it, by the same share.

$$p \leftarrow p \pm \eta\, (x - p)$$

- `lvq1_step(prototypes, proto_labels, x, label, lr)` returns the pair `(new_prototypes, winner)`: the prototypes after one row, $(P, D)$, and the number of the one that moved, as an `int`. `prototypes` is $(P, D)$, `proto_labels` is $(P,)$, and `x` is $(D,)$.
- `lvq1_train(prototypes, proto_labels, X, y, lr, rounds)` goes `rounds` times through all rows of `X`, $(N, D)$, in their order, and returns the prototypes at the end. In round $r = 0, 1, \dots$ the share is $\eta = \text{lr} \cdot (1 - r / \text{rounds})$, so the moves become smaller.
- `classify(prototypes, proto_labels, X)` returns the label of the nearest prototype for each row, $(N,)$.

### Example

Class 1 has two heaps, at $-6$ and $6$, and class 0 lies between them. The two prototypes of class 1 begin side by side in the wrong place.

```python
rng = np.random.default_rng(0)
y = np.arange(120) % 2
X = rng.normal(size=(120, 2))
X[y == 1, 0] += np.where(np.arange(60) % 2, 6.0, -6.0)
start = np.array([[0.0, 3.0], [1.0, 2.0], [-1.0, 2.0]])
names = np.array([0, 1, 1])
for rounds in (0, 1, 20):
    found = lvq1_train(start, names, X, y, lr=0.1, rounds=rounds)
    right = (classify(found, names, X) == y).mean()
    print(rounds, right.round(2), found.round(1).tolist())
```

```text output
0 0.5 [[0.0, 3.0], [1.0, 2.0], [-1.0, 2.0]]
1 1.0 [[-0.2, -0.0], [5.3, -0.2], [-6.3, 0.5]]
20 1.0 [[-0.0, 0.1], [5.7, 0.0], [-6.3, 0.2]]
```

### Rules

- Of several prototypes at the same distance, the one with the smallest number wins.
- With 0 rounds, `lvq1_train` returns the prototypes as they were, as a copy.
- The arrays that are passed in stay as they are.

### Hints

<details>
<summary>Hint 1: one formula with a sign</summary>

Toward and away differ only in the sign of the step. The difference `x - p` is the same.

</details>

<details>
<summary>Hint 2: who moves</summary>

Only one row of the array changes. Make a copy first, and change this row in the copy.

</details>

## Theory

### Where a prototype comes to rest

Among friends, a prototype moves like a running mean: it goes to the middle of the rows for which it is the nearest one. That is what a center does in [k-means](unsupervised-kmeans-centroid-update), one row at a time. The pushes come only from rows of the other class that lie in its region, so at the border. They move it back a little, and the border between two prototypes, which is always halfway, moves with it toward the enemy's side.

So the prototypes are placed to *classify* well, and not to describe the data. In the example, no center of a heap would have to be known.

### Why the steps get smaller

With a constant $\eta$, the prototype never stops: each row pulls it a little to and fro, by about $\eta$ times the width of the heap. If $\eta$ falls to 0, this trembling dies away.

## Explanation

Two mistakes are common. The first is to move all prototypes of the right class. Then they all go to the mean of the class, and the second one was for nothing. Only the winner moves, so that the prototypes divide the work.

The second is a large $\eta$ for the pushes. A prototype that is pushed a lot runs away from the data, wins no row any more, and is lost. If rows of the wrong class are frequent in its region, each push moves it farther, since the push grows with the distance. Later versions, LVQ2 and LVQ3, push only close to the border for this reason.

The result can be read: with ten prototypes, a model is ten typical cases. A doctor can look at them. That is why the method is still in use, though a [kernel machine](support-vector-machines-kernel-pegasos) or a forest is usually more accurate.

It is from Teuvo Kohonen, who is known for the self-organizing map. scikit-learn does not have it.

## Afterwards

<details>
<summary>What happens in LVQ when a training row comes in?</summary>

The nearest prototype moves: toward the row if it has the same label, and away from it if not. All others stay.

</details>

<details>
<summary>What can several prototypes for one class do that its mean cannot?</summary>

They stand for a class that consists of several heaps, or whose border is bent.

</details>

<details>
<summary>How does the final position differ from that of k-means?</summary>

K-means puts centers in the middle of the points. LVQ knows the labels, and shifts its prototypes so that the border between the classes is right.

</details>
