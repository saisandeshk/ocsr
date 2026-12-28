---
name: data-science-seaborn-heatmaps-correlation
title: Which columns say the same? (a heat map in a good order)
tags: [visualization, matplotlib, statistics]
difficulty: Intermediate
---

## Statement

Forty columns have 780 pairs. Nobody reads 780 correlations, but in a heat map one sees them: each number is a small square with a color. In the order of the file, the picture is a carpet with random spots. In a good order, columns that say the same thing stand next to each other, and the groups show up as squares along the diagonal.

![The same correlations in the order of the file and in a good order](plot.svg)

Write two functions for a matrix of correlations `C` of shape $(D, D)$.

- `chain(C)` returns an order, $(D,)$ whole numbers. It begins with column 0. The next one is always the column that is not in the order yet and has the largest *absolute* correlation with the last one in it. If several are equal, take the one with the smallest number.
- `heat_map(ax, C, names)` draws `C` in this order into `ax` with `ax.imshow`, and returns what that returns. The colors are those of the map `"RdBu_r"`, from -1 to 1. Both axes have the names of the columns as labels at the places 0 to $D - 1$, in the same order.

### Example

```python
import matplotlib.pyplot as plt

rng = np.random.default_rng(0)
size, mood = rng.normal(size=(2, 500))
noise = rng.normal(size=(5, 500))
data = np.stack([size, mood, -size, mood, size]) + 0.4 * noise
C = np.corrcoef(data)
names = ["height", "smiles", "speed", "jokes", "weight"]
order = chain(C)
print(C[0].round(2))
print([names[i] for i in order])
fig, ax = plt.subplots()
image = heat_map(ax, C, names)
print([t.get_text() for t in ax.get_yticklabels()], image.get_clim())
```

```text output
[ 1.   -0.01 -0.87 -0.02  0.86]
['height', 'speed', 'weight', 'jokes', 'smiles']
['height', 'speed', 'weight', 'jokes', 'smiles'] (-1.0, 1.0)
```

### Rules

- `C` is symmetric and has ones on its diagonal. It is not changed.
- `imshow` draws the first row at the top, and this stays so.

### Hints

<details>
<summary>Hint 1: what was used already</summary>

Take the row of absolute correlations of the last column, and set the places of all columns that are in the order already to -1. Then `argmax` finds the next one, and of equal ones the first.

</details>

<details>
<summary>Hint 2: rows and columns at once</summary>

`C[order][:, order]` arranges the rows first and then the columns.

</details>

## Theory

### White has to mean nothing

Correlations have a middle, 0, and two directions. So the colors need a middle as well: white for "nothing in common", red for one direction and blue for the other, darker the stronger.

Without `vmin=-1, vmax=1`, the lightest color goes to the middle of the numbers that happen to be there. If they lie between 0.2 and 1, then 0.6 becomes white, and a clear connection looks like none. This is the most frequent mistake with such maps, and nobody can see it in the picture.

### Why the absolute value?

A column that always moves against another one says the same as one that moves with it. In the example, `speed` is as good as `height` with the sign turned around. For a model it is the same information, so it belongs into the same group.

## Explanation

The chain is a short way to an order that is good enough. It begins at column 0 whatever that one is, and once it has left a group it does not come back. The usual tool is hierarchical clustering: join the two most similar columns again and again, and read the order from the tree. seaborn's `clustermap` does it, and draws the tree at the side.

What does one do with such groups? A linear model with two columns that say the same has weights that are nearly free: one can be large and the other negative, and the predictions stay the same. So one keeps one column of each group, or their mean, or uses a model with a penalty.

A white square does not mean that two columns have nothing to do with each other. The correlation sees straight lines only. A parabola has the correlation 0.

## Afterwards

<details>
<summary>Which colors does a map of correlations need, and how have the limits to be set?</summary>

A map with a light middle and two directions, with limits that are symmetric, from -1 to 1. Only then does white mean 0.

</details>

<details>
<summary>Why does one change the order of the columns in a heat map?</summary>

So that similar ones stand next to each other. Groups then become visible as squares along the diagonal.

</details>
