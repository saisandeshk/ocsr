---
name: data-science-matplotlib-figure-axes-lines
title: Growth looks like a wall, or like a straight line (lines and a log axis)
tags: [visualization, matplotlib]
difficulty: Beginner
---

## Statement

Three posts are shared, day after day. The first one has reached two million people, the others some thousands. On an ordinary axis, one sees a wall on the right and two flat lines, although the third post grows the fastest of all.

If something grows by the same *factor* each day, it is a straight line on a logarithmic axis. The steeper the line, the faster it grows, no matter how large it is.

![The same three posts on an ordinary axis and on a logarithmic one](plot.svg)

Write two functions.

- `growth_chart(ax, days, series)` draws into the axes `ax`. `series` is a dictionary from a name to the numbers for the `days`. For each entry there is one line, in the order of the dictionary, with the name as its label. The y axis is logarithmic, the x axis has the label `"day"`, the y axis the label `"people"`, and there is a legend.
- `doubling_time(days, values)` returns in how many days the values double. For that, fit a straight line to the natural logarithms of the values. With its slope $a$, the time is $\ln 2 / a$.

### Example

```python
import matplotlib.pyplot as plt

days = np.arange(10)
series = {"first": 2e5 * 1.29**days, "second": 900 * 1.15**days,
          "third": 20 * 1.9**days}
fig, ax = plt.subplots()
growth_chart(ax, days, series)
print([line.get_label() for line in ax.lines], ax.get_yscale())
for name, values in series.items():
    print(f"{name}: {values[-1]:,.0f} people, doubles in"
          f" {doubling_time(days, values):.1f} days")
```

```text output
['first', 'second', 'third'] log
first: 1,978,506 people, doubles in 2.7 days
second: 3,166 people, doubles in 5.0 days
third: 6,454 people, doubles in 1.1 days
```

### Rules

- `growth_chart` draws only into `ax`. It makes no figure of its own and does not call `plt.show()`.
- All values are above 0. They need not grow evenly: the line is fitted with least squares, as `np.polyfit` does.

### Hints

<details>
<summary>Hint 1: three words of matplotlib</summary>

A *figure* is the sheet of paper, *axes* are one coordinate system on it, and `ax.plot` puts one line into it. Everything else, such as `ax.set_yscale`, `ax.set_xlabel` and `ax.legend`, is a method of the axes as well.

</details>

<details>
<summary>Hint 2: the slope</summary>

`np.polyfit(x, y, 1)` returns the slope and the height at 0, in this order.

</details>

## Theory

### Why a straight line?

If the values are $c \cdot q^t$, their logarithm is $\ln c + t \ln q$. That is a straight line in $t$ with the slope $\ln q$. On a logarithmic axis, equal distances are equal *factors*: from 10 to 100 is as far as from 100 to 1,000.

So the axis turns the question around. An ordinary one answers "how many more?", a logarithmic one "how many times as many?".

### When not to use it

A logarithmic axis has no 0, and values of 0 or less have no place on it. People who do not know such axes think that the curve gets flatter and calm down, although it grows as fast as ever. If you use one, say it on the axis.

## Explanation

A function that draws gets its axes from the outside. So the same function works for a single picture, for one of six small ones, and in a test. Functions that call `plt.plot` draw into whichever axes happen to be the current ones, and that goes wrong as soon as there are two.

In the example, the third post has 6,454 people after nine days, and the first one two million. But the third doubles in 1.1 days, and the first in 2.7. If both go on like this, they meet after another 15 days.

Loss curves of training are often drawn on logarithmic axes on both sides. There, a power law such as $L = c \cdot N^{-0.1}$ becomes a straight line, and one can guess how it goes on.

## Afterwards

<details>
<summary>What does a straight line on a logarithmic y axis mean?</summary>

Growth by the same factor in each step. The slope says how large the factor is.

</details>

<details>
<summary>Why should a function that draws take the axes as an argument?</summary>

So the caller decides where the picture goes: alone, beside others, or in a test. A function that uses the current axes draws into the wrong ones sooner or later.

</details>
