---
name: data-science-box-plot-statistics
title: The same box for one hill and for two (box plots)
tags: [visualization, statistics]
difficulty: Beginner
---

## Statement

A box plot draws a whole column of numbers as a box with two whiskers. Ten of them fit side by side, and one sees at a glance which group is higher and which scatters more. For this it leaves out nearly everything. The two groups in the picture have the same box, and one of them has nobody in its middle.

![Two groups with the same box plot and their values beside it](plot.svg)

Write `box(x)` for values of shape $(N,)$. It returns a dictionary:

| key | what it is |
| --- | --- |
| `"q1"`, `"median"`, `"q3"` | the values below which a quarter, half and three quarters lie, from `np.percentile` |
| `"low"`, `"high"` | the ends of the whiskers: the smallest and the largest value of `x` that are not outliers |
| `"outliers"` | the outliers in ascending order, as an array |

A value is an outlier if it lies more than 1.5 times the length of the box away from the box: below $q_1 - 1.5\,(q_3 - q_1)$ or above $q_3 + 1.5\,(q_3 - q_1)$.

### Example

```python
one_hill = np.array([1, 3, 4, 4.9, 5, 5.1, 6, 7, 9])
two_hills = np.array([1, 3.9, 4, 4.1, 5, 5.9, 6, 6.1, 9])
for x in (one_hill, two_hills, np.append(one_hill, 14)):
    b = box(x)
    print(*(b[k] for k in ("low", "q1", "median", "q3", "high", "outliers")))

x = np.random.default_rng(0).normal(size=100_000)
print(len(box(x)["outliers"]) / len(x))
```

```text output
1.0 4.0 5.0 6.0 9.0 []
1.0 4.0 5.0 6.0 9.0 []
1.0 4.225 5.05 6.75 9.0 [14.]
0.00724
```

### Rules

- A value that lies exactly on the limit is no outlier.
- `x` can be in any order and has at least one value.

### Hints

<details>
<summary>Hint 1: the whisker ends at a value</summary>

The limit itself is only a number that one compares with. The whisker goes to the last value that is really there and not beyond the limit.

</details>

## Theory

### Outlier is only a word here

In a perfect bell, 0.7 percent of all values lie beyond the limits, as the last line shows. With 100,000 values, that makes 700 "outliers", and nothing is wrong with any of them. The dots in a box plot are values that deserve a look. To delete them because they are drawn as dots is a mistake that is made every day.

With skewed data, such as incomes or waiting times, there are far more of them, all on one side. There, a box plot of the logarithms says more.

### What five numbers cannot say

A box knows where the quarters of the data are and nothing about how they are spread inside. One hill, two hills and an even spread can have the same box. So with fewer than about a hundred values, it is better to draw all of them as dots, beside the box or without it.

## Explanation

The most frequent mistake is to draw the whiskers up to the limits. Then they always have the same length on both sides, and end where no value is.

John Tukey, who made the box plot popular in the 1970s, wanted something that can be drawn with a pencil. The factor 1.5 is his, too. Asked for the reason, he is said to have answered that 1 is too small and 2 is too large.

The quartiles of small groups can be calculated in several ways, and programs differ in it. So the same data can have slightly different boxes in two of them.

## Afterwards

<details>
<summary>What do the box and the whiskers of a box plot show?</summary>

The box goes from the lower to the upper quartile, with the median in it. The whiskers end at the last values that are at most 1.5 box lengths away.

</details>

<details>
<summary>Why should one not delete the dots of a box plot?</summary>

They are only values beyond a limit. In a perfect bell there are 7 of them for each thousand values, and nothing is wrong with them.

</details>
