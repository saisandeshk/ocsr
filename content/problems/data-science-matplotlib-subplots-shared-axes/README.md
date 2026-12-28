---
name: data-science-matplotlib-subplots-shared-axes
title: Two scales in one picture prove anything (two panels instead)
tags: [visualization, matplotlib]
difficulty: Intermediate
---

## Statement

The number of visitors and the temperature of a server, in one picture, with one scale on the left and another on the right. The two lines run side by side, and everybody sees the connection. But the scales were chosen by whoever drew it. With other ones the lines cross in May, or lie far apart, or one is flat. Each of these pictures shows the same numbers.

![Twice the same two columns with two scales in one picture, and then as two panels](plot.svg)

Two honest pictures are nearly as short. Either each quantity gets its own panel, one below the other, with the same x axis. Or both are brought to the same unit first, for example percent of their first value.

Write two functions. `series` is a dictionary from a name to the numbers for the places `x`.

- `panels(x, series)` makes a figure with one panel for each entry, from top to bottom in the order of the dictionary. Each panel has one line, and the name as the label of its y axis. All panels share their x axis, so that they show the same range, and the numbers of the x axis stand under the lowest one only. It returns the pair of the figure and the list of the axes, from top to bottom.
- `indexed(series)` returns a dictionary with the same names, in which each entry is given in percent of its first value.

### Example

```python
x = np.arange(6)
series = {"visitors": np.array([200, 220, 260, 300, 310, 330]),
          "degrees": np.array([40.0, 41, 41, 44, 45, 46])}
fig, axes = panels(x, series)
print(len(axes), [ax.get_ylabel() for ax in axes])
axes[0].set_xlim(1, 4)
print(*axes[1].get_xlim())
for name, values in indexed(series).items():
    print(name, values.round(1))
```

```text output
2 ['visitors', 'degrees']
1.0 4.0
visitors [100. 110. 130. 150. 155. 165.]
degrees [100.  102.5 102.5 110.  112.5 115. ]
```

### Rules

- With one entry, the list has one element.
- `panels` does not call `plt.show()`. The first values are not 0, and `series` is not changed.

### Hints

<details>
<summary>Hint 1: several axes at once</summary>

`plt.subplots(3, 1, sharex=True)` makes three axes below each other. What it returns is an array, except with a single panel. `squeeze=False` makes it an array with two dimensions in every case.

</details>

<details>
<summary>Hint 2: what sharing does</summary>

With `sharex=True`, a new range in one panel goes to all of them, and only the lowest one keeps its numbers.

</details>

## Theory

### Why two scales mislead

A scale has two numbers that one can choose: where it begins and where it ends. With these two, a line can be moved and stretched at will. So any two lines that both rise can be laid on top of each other. That they do so is a decision of the one who draws, and no property of the data. The same holds for the point at which they cross. It looks as if something happened there, and with another scale it is somewhere else.

### What each of the others shows

*Panels* compare *when* something happens: a bend in the upper one stands exactly above a bend in the lower one. How strong it is has to be read from each scale.

*Percent of the first value* compares *how much* something has changed. One axis is enough, since both have the same unit now. The choice that is left is the first value. If that one is unusually low, everything looks like growth.

## Explanation

If the question is whether two quantities belong together, there is a better picture than both: draw one against the other, a point for each day. In time, nearly everything rises, and two rising lines show nothing more than that.

Two scales are fine where the second one is only another unit for the first: degrees in Celsius on the left and in Fahrenheit on the right. There, nobody can choose anything. `ax.secondary_yaxis` is made for this.

`ax.twinx()` is how one draws the picture with two scales. It is good to know the name, in order to recognize it.

## Afterwards

<details>
<summary>Why is a picture with one scale on the left and another on the right misleading?</summary>

Both scales are chosen freely. With them, two lines can be laid on top of each other or be made to cross at any place.

</details>

<details>
<summary>What can one draw instead?</summary>

Two panels below each other with the same x axis, or both quantities in percent of their first value on one axis.

</details>
