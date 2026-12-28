---
name: data-science-histogram-bins
title: How wide should the boxes be? (histogram)
tags: [visualization, statistics]
difficulty: Beginner
---

## Statement

A geyser erupts for a few minutes, again and again. How long does it take? One draws a histogram, and sees that long eruptions are more frequent than short ones. Somebody else draws the same numbers with narrower boxes and sees two hills, one at two minutes and one at four, and nearly nothing in between. The numbers are the same. The width of the boxes has decided what is seen.

![The same 270 eruptions in boxes of 2 minutes, 0.4 minutes and 0.02 minutes](plot.svg)

There is a rule that is a good place to begin, from Freedman and Diaconis. For $N$ values with the quartiles $q_1$ and $q_3$ it takes the width

$$w = \frac{2\,(q_3 - q_1)}{\sqrt[3]{N}}$$

Write two functions for an array `x` of shape $(N,)$.

- `box_width(x)` returns this width, with the quartiles of `np.percentile`.
- `histogram(x, width)` returns a pair `(edges, counts)`. The edges are whole multiples of `width`: the first box is the one that holds the smallest value, the last one that which holds the largest. A value on an edge belongs to the box on its right. With $K$ boxes, `edges` has the shape $(K+1,)$ and `counts`, whole numbers, $(K,)$.

### Example

```python
rng = np.random.default_rng(0)
x = np.concatenate([rng.normal(2, 0.25, 100), rng.normal(4.3, 0.4, 170)])
print("rule:", box_width(x).round(3))
for width in (2, 0.5):
    edges, counts = histogram(x, width)
    print(edges, counts)
```

```text output
rule: 0.689
[0 2 4 6] [ 47  95 128]
[1.  1.5 2.  2.5 3.  3.5 4.  4.5 5.  5.5 6. ] [ 2 45 52  1  5 37 76 46  5  1]
```

### Rules

- Boxes without any value are there, with the count 0.
- The values can be negative. `width` is above 0.
- No value in the tests lies so close to an edge that rounding decides.

### Hints

<details>
<summary>Hint 1: the number of the box</summary>

With edges at multiples of $w$, the value $x$ lies in the box with the number $\lfloor x / w \rfloor$. For negative values as well?

</details>

<details>
<summary>Hint 2: counting</summary>

`np.bincount` counts how often 0, 1, 2 and so on occur. So let the numbers of the boxes begin with 0.

</details>

## Theory

### Too wide and too narrow

Wide boxes hide what is there. Narrow ones show what is not there: with a handful of values in each box, chance alone makes mountains and valleys. In the picture on the right, nearly half of the boxes between the first and the last are empty.

With more data, the boxes can be narrower, but slowly. The third root says that eight times as many values allow for boxes half as wide.

### Why edges at whole multiples?

If the first edge is the smallest value, then one more value can move all boxes. Two groups drawn above each other then have different edges and cannot be compared. With multiples of the width, both have the same edges, and round ones as well.

## Explanation

The rule takes the quartiles and not the standard deviation, so a single wild value does not change it. It is made for one hill. With two hills far apart, the quartiles lie in different hills, the distance between them is large, and the boxes become too wide. In the example it is still narrow enough to show both.

So the rule is where one begins and not where one ends. The habit that helps: look at three widths before you believe a hill.

`np.histogram(x, bins="fd")` uses the same rule, but begins at the smallest value and divides the range evenly. There, the last box includes its right edge, which all others do not.

## Afterwards

<details>
<summary>Why should one draw a histogram with several widths?</summary>

Wide boxes can hide two hills, and narrow ones show hills that are only chance. What is seen with all sensible widths is probably there.

</details>

<details>
<summary>How do the boxes change if there are eight times as many values?</summary>

By the rule of Freedman and Diaconis they get half as wide, since the width falls with the third root of the number.

</details>
