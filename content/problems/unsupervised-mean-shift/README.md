---
name: unsupervised-mean-shift
title: Every point climbs its hill (mean shift)
tags: [clustering, density]
difficulty: Intermediate
---

## Statement

Imagine the points as a landscape: where there are many, it is high. *Mean shift* lets a walker start at each point and climb. All who arrive at the same summit belong to the same group. Nobody has to say how many groups there are. The landscape decides, and it depends on how one looks at it.

A walker at $z$ goes to the weighted mean of *all data points*, in which the near ones count more:

$$z \leftarrow \frac{\sum_n w_n x_n}{\sum_n w_n}, \qquad w_n = e^{-\lVert x_n - z \rVert^2 / (2 h^2)}$$

This is always a step uphill. The *bandwidth* $h$ says how far the walker sees.

- `climb(X, bandwidth, steps)` returns where the walkers are after so many steps, $(N, D)$. Walker $n$ starts at point $n$ of `X`, $(N, D)$. All walkers move, and the data points stay where they are.
- `mean_shift(X, bandwidth, steps=300)` returns a label for each point, $(N,)$. Let all walkers climb, and then go through them in order: a walker that is closer than half a bandwidth to the first member of an existing group joins this group, the oldest one if there are several. Otherwise it founds a new group. Groups are numbered 0, 1, 2, … in the order in which they were founded.

### Example

Three heaps of 30 points on a line, at 0, 5 and 12. How many groups there are depends on how sharply one looks.

```python
rng = np.random.default_rng(0)
X = np.concatenate([rng.normal(c, 1, size=30) for c in (0, 5, 12)])[:, None]
for bandwidth in (0.2, 1.0, 3.0, 8.0):
    labels = mean_shift(X, bandwidth)
    print(bandwidth, labels.max() + 1, "groups", np.bincount(labels)[:6])
print(climb(X, 1.0, 300)[[0, 40, 80]].round(2).ravel())
```

```text output
0.2 13 groups [12 12  5  1  5 18]
1.0 3 groups [30 30 30]
3.0 2 groups [60 30]
8.0 1 groups [90]
[-0.12  5.32 12.12]
```

### Rules

- The bandwidth is above 0, otherwise `mean_shift` raises a `ValueError`.
- The founder's place decides who joins, not the mean of the group.
- `X` is not changed.

### Hints

<details>
<summary>Hint 1: two sets of points</summary>

The walkers begin at the data points, and then they are something else. If you overwrite `X` with the new places, the landscape moves along with the walkers. What do the distances have to be measured between?

</details>

<details>
<summary>Hint 2: all walkers in one line</summary>

With a table of weights of the shape (walkers, points), `weights @ X` adds up over the points. By what does each row have to be divided?

</details>

## Theory

### Why the mean leads uphill

The height of the landscape at $z$ is $f(z) = \sum_n e^{-\lVert x_n - z \rVert^2 / (2h^2)}$. Its slope is

$$\nabla f(z) = \frac{1}{h^2} \sum_n w_n (x_n - z) = \frac{\sum_n w_n}{h^2} \Big( \frac{\sum_n w_n x_n}{\sum_n w_n} - z \Big)$$

The bracket is the step of the walker. So each step points in the direction in which the landscape rises the fastest, and its length is right by itself: long where few points are, and short near the summit. There is no learning rate to choose.

### What the bandwidth does

A walker with a short sight sees every little bump as a mountain. With a very small $h$, each point is its own summit. With a very large one, all the hills run together into one. For two equal heaps of width $\sigma$ at the distance $d$, the valley between them disappears when $h$ reaches about $\sqrt{d^2/4 - \sigma^2}$.

## Explanation

Compared with k-means, one number is exchanged for another: the bandwidth instead of the number of groups. That is a gain if one knows from the subject what "close" means. On a photograph, "colors that differ by less than 10" makes sense, and "seven groups" does not.

The groups can have any size, and a lonely point keeps a hill of its own. It is therefore a natural way to find outliers. The shape is less free than in [DBSCAN](problem-96-dbscan-region-query), since a long ridge has several summits and is cut into pieces.

The cost is $N^2$ distances per step, for hundreds of steps. `MeanShift` in scikit-learn starts fewer walkers and lets each see only the points within the bandwidth, all with the same weight. In many dimensions the method fails, because there are no hills any more: everything is about equally far from everything.

The rule that walkers within half a bandwidth belong together is needed because nobody arrives exactly at the summit. The steps become ever smaller.

## Afterwards

<details>
<summary>What does mean shift ask you for, instead of the number of groups?</summary>

The bandwidth: how far each point sees. Together with the data, it decides how many hills there are.

</details>

<details>
<summary>Why does a step to the weighted mean lead uphill?</summary>

The difference between this mean and the current place is the slope of the density, up to a positive factor.

</details>

<details>
<summary>What goes wrong if the data points move along with the walkers?</summary>

The landscape changes with each step. The points contract, and one no longer climbs the hills of the data.

</details>
