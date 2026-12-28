---
name: data-science-matplotlib-histograms
title: Two groups in one histogram, one of them tiny (density)
tags: [visualization, matplotlib]
difficulty: Intermediate
---

## Statement

A model gives every payment a score between 0 and 1. How well does it tell fraud from the rest? One draws two histograms above each other, that of 10,000 good payments and that of 200 frauds, and sees the first one only. Two hundred values in twenty boxes are a flat line at the bottom.

![Scores of 10,000 good payments and 200 frauds as counts and as densities](plot.svg)

If one divides each count by the size of its group and by the width of the box, both histograms have the area 1, and their *shapes* can be compared. For this, both need the same boxes.

Write `compare(ax, groups, boxes)`. `groups` is a dictionary from a name to an array of values. The range from the smallest to the largest value of *all* groups together is divided into `boxes` boxes of the same width. Into `ax`, one outline is drawn for each group with `ax.stairs`, in the order of the dictionary, with a label `"good (10,000)"` that says how many values there are, and there is a legend.

It returns the pair of the edges, $(B + 1,)$, and a dictionary from name to the heights, $(B,)$.

### Example

```python
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)
groups = {"good": rng.beta(2, 9, 10_000), "fraud": rng.beta(6, 4, 200)}
fig, ax = plt.subplots()
edges, heights = compare(ax, groups, 8)
for name, h in heights.items():
    print(f"{name:6}", h.round(2), "area", round(np.sum(h * np.diff(edges)), 3))
print([t.get_text() for t in ax.get_legend().get_texts()])
print(np.histogram(groups["fraud"], edges)[0])
```

```text output
good   [2.84 3.32 1.62 0.55 0.11 0.02 0.   0.  ] area 1.0
fraud  [0.   0.   0.17 1.35 2.5  2.46 1.48 0.51] area 1.0
['good (10,000)', 'fraud (200)']
[ 0  0  4 32 59 58 35 12]
```

### Rules

- A value on an edge belongs to the box on its right, and the largest value to the last box, as in `np.histogram`.
- The label is made with `f"{name} ({len(values):,})"`.
- Each group has at least one value, and there are at least two different values in all groups together.

### Hints

<details>
<summary>Hint 1: the same edges for all</summary>

`np.histogram(values, edges)` counts with edges that are given. Calculate them once from all values, for example with `np.concatenate`.

</details>

<details>
<summary>Hint 2: from a count to a height</summary>

The height times the width of the box has to be the share of the group that is in it. So divide by both.

</details>

## Theory

### What the height means

The area of a box is the share of its group. The height itself is a *density*, "share per unit of the score", and can be above 1. If a box has a width of 0.1 and the height 3, then 30 percent of the group are in it.

So this picture answers: "where do the values of a group lie?" It no longer answers: "how many are there?" Where the two curves cross, near 0.4, they are equally high, and yet there are 50 times as many good payments as frauds. This is why the label says how large each group is.

### Outlines

Two filled histograms cover each other, and with transparent colors a third color appears where they overlap. Outlines cannot hide each other. With more than three groups even they get hard to read, and [curves of the shares](data-science-ecdf) or small pictures side by side are better.

## Explanation

`ax.hist(values, bins=edges, density=True, histtype="step")` does the same for one group. The mistake that it invites is to call it twice with `bins=20`. Each group then gets boxes over its own range, with different widths, and the heights mean different things.

For a decision, the question is mostly the other one: of all payments with a score above 0.5, how many are frauds? For that, the sizes of the groups count, and the densities mislead. Multiply each with the size of its group, and the picture tells the truth about that, and little about the small group. Both pictures are right. They answer different questions.

## Afterwards

<details>
<summary>How can the distributions of two groups of very different sizes be compared in one picture?</summary>

With the same boxes for both, and with densities in place of counts, so that each histogram has the area 1. The sizes are said in the labels.

</details>

<details>
<summary>What can one not see any more in such a picture?</summary>

How many values there are. Where two densities are equally high, the large group still has far more values.

</details>
