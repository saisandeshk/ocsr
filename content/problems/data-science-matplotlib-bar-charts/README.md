---
name: data-science-matplotlib-bar-charts
title: A bar chart that lies (bars begin at zero)
tags: [visualization, matplotlib]
difficulty: Beginner
---

## Statement

Three models have an accuracy of 96.8, 97.4 and 98.1 percent. On the slide, the bar of the best one is four times as long as that of the worst. The axis begins at 96.4. The numbers beside the bars are right, and everybody remembers the lengths.

![The same three numbers with an axis from 96.4 on and one from 0 on](plot.svg)

A bar says its number with its length. So its axis has to begin at 0. Write two functions.

- `bars(ax, values)` draws a dictionary from name to number into `ax`, as horizontal bars with `ax.barh`. The largest value stands at the top, and equal ones keep the order of the dictionary, the first above the others. Behind the end of each bar stands its number as a text, written with `f"{value:g}"`. The axis of the numbers has no ticks, since the numbers stand at the bars, and its range contains 0.
- `exaggeration(values, start)` says how much a chart lies whose axis begins at `start`. Take the ratio of the longest bar to the shortest as it is drawn, and divide it by the true ratio of the largest number to the smallest.

### Example

```python
import matplotlib.pyplot as plt

accuracy = {"small": 96.8, "large": 98.1, "medium": 97.4}
fig, ax = plt.subplots()
bars(ax, accuracy)
print([t.get_text() for t in ax.get_yticklabels()], ax.get_xlim()[0])
print([t.get_text() for t in ax.texts])
for start in (0, 90, 96.4):
    print(start, round(exaggeration(accuracy, start), 2))
```

```text output
['small', 'medium', 'large'] 0.0
['96.8', '97.4', '98.1']
0 1.0
90 1.18
96.4 4.19
```

### Rules

- The names of the bars are the labels of the ticks of the y axis, from bottom to top.
- In `bars`, the numbers can also be negative or 0, and there is at least one. For `exaggeration`, all are above `start`, and `start` is at least 0.
- Each text belongs to `ax.texts`, in the same order as the bars, from the bottom to the top.

### Hints

<details>
<summary>Hint 1: from the bottom to the top</summary>

`ax.barh(names, numbers)` draws the first bar at the bottom. So the list has to go from the smallest to the largest, and with equal numbers the *last* one of the dictionary comes first.

</details>

<details>
<summary>Hint 2: numbers at the bars</summary>

`ax.bar_label(container, labels=[...])` writes a text at the end of each bar. The container is what `ax.barh` returns.

</details>

## Theory

### Length and place

We read a bar as a length, and lengths are compared as ratios: twice as long is twice as much. A dot is read as a place on a scale, and there only distances count. So a chart with dots may begin at 96, and a chart with bars may not.

This is the way out if a small difference matters. From 96.8 to 98.1, the errors have fallen from 3.2 to 1.9 percent, by more than a third. Dots on an axis from 95 to 100 show it, or bars of the *errors*, from 0 on.

### Why an order?

In the order of the alphabet, one has to search for the largest. With sorted bars, the picture says it at once. The exception are names that have an order of their own, such as months or age groups.

## Explanation

Horizontal bars have room for their names. Upright ones force long names to stand slanted, and nobody likes to read that.

With the numbers at the bars, the axis below repeats what is there already. Every line that says nothing new takes attention away from the ones that do.

Edward Tufte called the second function the *lie factor*, in a book from 1983: the size of the effect in the picture, divided by its size in the data. He found factors of more than 10 in newspapers.

The same trick exists with pictures in place of bars. If a can of twice the oil is drawn twice as high and twice as wide, its area is four times as large, and as a body it seems to hold eight times as much.

## Afterwards

<details>
<summary>Why must the axis of a bar chart begin at 0, while that of a scatter plot need not?</summary>

A bar is read by its length, and lengths are compared as ratios. Points are read by their place, and there only distances count.

</details>

<details>
<summary>The difference between two values is small but important. How can it be drawn honestly?</summary>

With dots on an axis that shows only this range, or by drawing the quantity in which it is large, such as the errors in place of the accuracy.

</details>
