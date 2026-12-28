---
name: data-science-matplotlib-assemble-dashboard
title: Twelve small pictures, one scale (small multiples)
tags: [visualization, matplotlib]
difficulty: Intermediate
---

## Statement

Twelve shops in one picture make a tangle of lines. Twelve pictures beside each other are clear, if one can compare them. For that, all need the same scale. If each has its own, a shop that sells 3 and one that sells 3,000 look the same.

A trick makes them even better: in each small picture stand all the others as well, in gray. So one sees not only how a shop does but also whether that is much or little.

![Six shops, each in a small picture of its own, with all others in gray behind it](plot.svg)

Write `small_multiples(x, series, columns)`. `series` is a dictionary from a name to the numbers for the places `x`. The function makes a figure with a grid of axes that has `columns` columns and as many rows as are needed. The entries fill it row by row, from the left to the right, in the order of the dictionary.

In each small picture stand first the lines of all *other* entries, in the color `"0.85"`, in their order, and then its own line in `"tab:blue"`. The title is the name. All have the same limits on both axes. Axes that are not needed are made invisible with `ax.set_visible(False)`. It returns the pair of the figure and a dictionary from each name to its axes.

### Example

```python
x = np.arange(8)
series = {f"shop {i}": 10 * (i + 1) + np.arange(8) * (i - 2) for i in range(5)}
fig, axes = small_multiples(x, series, columns=3)
print(len(fig.axes), "axes, visible:", sum(ax.get_visible() for ax in fig.axes))
for name, ax in axes.items():
    grid = ax.get_subplotspec()
    print(name, "row", grid.rowspan.start, "column", grid.colspan.start,
          len(ax.lines), "lines, up to", round(ax.get_ylim()[1], 1))
```

```text output
6 axes, visible: 5
shop 0 row 0 column 0 5 lines, up to 67.4
shop 1 row 0 column 1 5 lines, up to 67.4
shop 2 row 0 column 2 5 lines, up to 67.4
shop 3 row 1 column 0 5 lines, up to 67.4
shop 4 row 1 column 1 5 lines, up to 67.4
```

### Rules

- There is at least one entry. With fewer entries than columns, the grid still has all columns, and one row.
- The own line is the last one in `ax.lines`, so that it lies above the others.
- The function does not call `plt.show()`.

### Hints

<details>
<summary>Hint 1: how many rows?</summary>

`math.ceil(n / columns)`, or `-(-n // columns)` without any import.

</details>

<details>
<summary>Hint 2: the same limits</summary>

`plt.subplots(rows, columns, sharex=True, sharey=True, squeeze=False)` keeps the limits of all axes the same. Its result is an array, and `axes.flat` goes through it row by row.

</details>

## Theory

### Small multiples

The name is from Edward Tufte: the same small picture again and again, with other data. One learns how to read the first one, and then can read all of them. The eye compares shapes at the same place far better than colors in a tangle.

They are at their best with between four and about thirty groups. With two, both lines fit into one picture. With a hundred, one shows the twelve that are unusual, and says how they were chosen.

### The order

Here the order is that of the dictionary. For people it helps to sort the pictures by something: by the last value, or by how much a shop has grown. Then the grid itself says something, since the upper left corner is the top of the list.

## Explanation

The same scale has a price. If one shop is ten times as large as all others, these become flat lines. Then one can use percent of the first value, or a logarithmic scale, or give each its own scale and say so in large letters.

With shared axes, only the pictures on the left and at the bottom show numbers. If the last row is not full, the ones above the gaps have none under them. In the picture above there are six shops and three columns, so there is no gap.

An animation with a button for each shop shows the same data. But one has to keep a picture in mind to compare it with the next. In a grid, all are there at the same time.

## Afterwards

<details>
<summary>What are small multiples, and what do they need?</summary>

The same small picture for each group, in a grid. All need the same scales, since otherwise they cannot be compared.

</details>

<details>
<summary>Why does one draw all other groups in gray behind each small picture?</summary>

They show what is usual. So one sees at once whether a group is high or low, without looking into the other pictures.

</details>
