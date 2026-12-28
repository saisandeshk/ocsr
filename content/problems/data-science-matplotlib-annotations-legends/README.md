---
name: data-science-matplotlib-annotations-legends
title: Say it in the picture (labels at the lines)
tags: [visualization, matplotlib]
difficulty: Intermediate
---

## Statement

Five lines in five colors, and a legend in the corner. To read it, one has to look back and forth between the lines and the legend, for each line again, and in the end one has to find out what one was supposed to see. A picture for somebody else should say it: the title is the finding, the line that it is about has a color, the others are gray, and each name stands at the end of its line.

![Five lines with a legend, and the same five with one of them in color and names at the ends](plot.svg)

If two lines end close to each other, their names would lie on top of each other. So they have to be moved apart first.

Write two functions.

- `apart(places, gap)` returns new places, as an array in the order of `places`, that keep their order from low to high and are at least `gap` apart. Go from the lowest to the highest: each one stays where it is if that is far enough above the one before, and otherwise it is moved up to exactly `gap` above it. Of equal places, the one that comes first in the array is the lower one.
- `tell(ax, x, series, main, title, gap)` draws. `series` is a dictionary from a name to the numbers for the places `x`. Each entry is a line: that of `main` in the color `"tab:orange"`, all others in `"0.7"`, a light gray. Each name stands as a text at the end of its line, in the color of the line: at the last place of `x`, and at the height that `apart` gives for the last values. The title stands on the left, with `loc="left"`. There is no legend.

### Example

```python
import matplotlib.pyplot as plt

print(apart(np.array([5.0, 1.0, 5.2, 5.1]), 1.0))
print(apart(np.array([3.0, 9.0]), 1.0))
x = np.array([2022, 2023, 2024, 2025])
series = {"north": np.array([30, 31, 30, 32]), "south": np.array([25, 27, 31, 41]),
          "west": np.array([33, 32, 33, 33])}
fig, ax = plt.subplots()
tell(ax, x, series, "south", "The south has overtaken all others", gap=2)
for t in ax.texts:
    place, height = t.get_position()
    print(f"{t.get_text()} at {place}, {height:.0f} in {t.get_color()}")
```

```text output
[5. 1. 7. 6.]
[3. 9.]
north at 2025, 32 in 0.7
south at 2025, 41 in tab:orange
west at 2025, 34 in 0.7
```

### Rules

- The lines and the texts are in the order of the dictionary.
- `places` is not changed, and is an array of floats.
- A distance that is too small by less than $10^{-9}$ is far enough.

### Hints

<details>
<summary>Hint 1: from low to high, and back</summary>

`order = np.argsort(places, kind="stable")` gives the numbers of the places from low to high. If you write the results into a new array at exactly these numbers, they stand in the old order again.

</details>

<details>
<summary>Hint 2: text in the picture</summary>

`ax.text(x, y, "name", color=..., va="center")` puts a text at a place of the axes. `va` says that its middle is at the height `y`.

</details>

## Theory

### Color is for what counts

An eye finds one orange line among gray ones at once, without searching. Among five colors it finds none, since each asks for the same attention. Gray lines are not useless: they say what is normal, and without them nobody could see what is special about the orange one.

Colors in a legend have another problem. About one in twelve men sees red and green as nearly the same. Names at the lines need no color at all.

### The title

"Sales by region, 2022 to 2025" says what the axes say already. "The south has overtaken all others" says what one should look for, and whoever looks can check whether it is true. If no such sentence can be found, the picture is perhaps not needed.

## Explanation

The function moves names upwards only. If the last three lines end at the very top, the highest name can leave the picture. Programs that do this better move names in both directions and keep the sum of all shifts small. For five lines, the short way is good enough.

Matplotlib puts a legend where it covers the least, and the text at the end of the lines needs room on the right: `ax.margins(x=0.15)` or a wider range makes it.

For pictures that one makes only for oneself, all this is not worth it. There, a legend and no title are fine. The work belongs to the one picture of ten that others will see.

## Afterwards

<details>
<summary>How can a chart with many lines be made readable?</summary>

One line in color and the others in gray, names at the ends of the lines in place of a legend, and a title that says the finding.

</details>

<details>
<summary>What should the title of a chart say?</summary>

What one is supposed to see in it, as a sentence that can be checked with the picture. What the axes show is written on the axes.

</details>
