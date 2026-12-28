---
name: data-science-kernel-density
title: A small hill on each point (kernel density)
tags: [visualization, statistics]
difficulty: Intermediate
---

## Statement

A histogram has edges, and it changes when they are moved. There is a way without edges: put a small bell on each value, and add all of them up. Where many values lie close together, the bells pile up to a hill. What remains to be chosen is how wide the bells are, the *bandwidth* $h$.

![The same 60 values with a narrow, a fitting and a wide bell](plot.svg)

For values $x_1 \dots x_N$, the density at a place $g$ is the mean of $N$ bells:

$$f(g) = \frac1N \sum_{i=1}^{N} \frac{1}{h\sqrt{2\pi}}\, e^{-\frac12 \left(\frac{g - x_i}{h}\right)^2}$$

Write three functions. `x` has the shape $(N,)$.

- `density(x, grid, h)` returns the density at all places of `grid`, $(G,)$.
- `bandwidth(x)` returns the $h$ of Silverman's rule: $0.9 \cdot \min(s,\ (q_3 - q_1) / 1.34) \cdot N^{-1/5}$, with the standard deviation $s$ (divided by $N - 1$) and the quartiles of `np.percentile`.
- `hills(grid, f)` returns the places of the grid at which the curve is higher than directly before and directly after, as an array.

### Example

```python
rng = np.random.default_rng(3)
x = np.concatenate([rng.normal(2, 0.4, 25), rng.normal(5, 0.7, 35)])
grid = np.linspace(-8, 15, 2301)
for h in (0.08, bandwidth(x), 2.0):
    f = density(x, grid, h)
    places = hills(grid, f).round(1)
    print(f"h = {h:.2f}, area {np.trapezoid(f, grid):.3f}, hills:",
          len(places), "at", places[:2], "..." if len(places) > 2 else "")
```

```text output
h = 0.08, area 1.000, hills: 16 at [1.  1.2] ...
h = 0.65, area 1.000, hills: 2 at [2.  5.2] 
h = 2.00, area 1.000, hills: 1 at [3.9]
```

### Rules

- `grid` is sorted. Its first and its last place are never a hill.
- Do not use a loop over the values: `density` has to be quick with 2,000 values and 1,000 places.

### Hints

<details>
<summary>Hint 1: all pairs at once</summary>

`grid[:, None] - x` has the shape $(G, N)$: the distance of each place from each value.

</details>

<details>
<summary>Hint 2: neighbors</summary>

`f[1:-1]` are all places that have two neighbors. `f[:-2]` are those before them and `f[2:]` those after them.

</details>

## Theory

### Why the area is 1

Each bell has the area 1, and the mean of $N$ such bells has it as well. So the curve is a density: the area between two places is the share of values that one expects there. Its height is no share. It can be above 1 if the values lie close together, and it has a unit: "per minute", if the values are minutes.

### Bias and noise

With a small $h$, the curve follows each single value, and another sample would give another curve. With a large $h$, every sample gives the same curve, and it is the wrong one, since all hills flow into each other. The best $h$ lies in between and gets smaller with more data, as $N^{-1/5}$, so very slowly.

Silverman's rule is best if the data come from one bell. With several hills it is too wide, though here it still shows both.

## Explanation

The curve knows nothing about limits. Waiting times cannot be negative, and still the bells of values close to 0 reach to the left of it. A curve that shows a part of the people waiting for less than no time is a sign that a density was drawn where it does not fit. One can reflect the values at the border, or take the logarithm first.

A density looks smoother and more certain than the data are. With 20 values, dots on a line are more honest. It is good for comparing groups, since several curves can lie above each other where several histograms cannot.

SciPy has `gaussian_kde`. Its default bandwidth is another rule, $s \cdot N^{-1/5}$, which is wider than this one and hides second hills more often.

## Afterwards

<details>
<summary>What does a kernel density estimate do, and what does one have to choose?</summary>

It puts a small bell on each value and takes the mean of all. The width of the bells is the choice: too narrow shows chance, too wide hides hills.

</details>

<details>
<summary>What does the height of a density curve mean?</summary>

Not a share. Only the area under a part of the curve is a share, and the whole area is 1.

</details>
