---
name: math-directional-derivatives
title: Why mountain roads have bends
tags: [math, calculus, gradient]
difficulty: Intermediate
---

## Statement

A hillside rises by 50 meters for every 100. A road may rise by 10 at most. So it does not go straight up but slants across the slope, and turns around every so often. In which direction does it have to run?

The *gradient* $\nabla f$ holds the slopes to the east and to the north. In any other direction, given by a vector $u$ of length 1, the slope is

$$\nabla f \cdot u$$

This is the *directional derivative*. It is largest if $u$ points along the gradient, and there it is $\lVert \nabla f \rVert$. For a gentler road, $u$ has to stand at an angle to it.

Write two functions. `gradient(f, x)`, which you wrote in [another problem](math-partial-derivatives), is there already.

`slope_along(f, x, direction)` returns the slope of `f` at `x` in this direction, as a `float`. `x` and `direction` are $(N,)$, and `direction` may have any length but 0.

`headings(f, x, rise)` is for a map with two axes. It returns the two directions of length 1, each $(2,)$, in which the slope is exactly `rise`. If the hill is nowhere that steep at `x`, it returns `None`.

### Example

This hillside rises by 3 for 10 to the east and by 4 for 10 to the north, which is 5 for 10 straight up. A road with a rise of 1 for 10 runs far to one side or to the other.

```python
def hill(x):
    return 0.3 * x[0] + 0.4 * x[1]

here = np.array([0.0, 0.0])
print(round(slope_along(hill, here, np.array([3, 4])), 3))
left, right = headings(hill, here, 0.1)
print(left.round(3), right.round(3))
print(headings(hill, here, 0.6))
```

```text output
0.5
[-0.664  0.748] [ 0.904 -0.428]
None
```

### Rules

- The first of the two directions is the one that you reach by a turn to the left from the steepest way up, as seen on a map with the first axis to the right and the second one up.
- `rise` may be 0 or negative. The gradient is not 0, and the tests ask for no `rise` that is closer than `1e-6` to the steepest one.
- The tests allow an error of `1e-6`.

### Hints

<details>
<summary>Hint 1: slope in a direction</summary>

How far do you get with one step along `direction`? A slope is a rise per unit of way.

</details>

<details>
<summary>Hint 2: which angle?</summary>

For two vectors, the dot product is length times length times the cosine of the angle between them. One length is 1, the other one is $\lVert \nabla f \rVert$. What is the cosine if the result has to be `rise`?

</details>

<details>
<summary>Hint 3: building the directions</summary>

Take the direction of the gradient, and that direction turned by 90 degrees to the left. $(a, b)$ becomes $(-b, a)$. How much of each do you need?

</details>

## Theory

### Why the slope is a dot product

A small step $h$ along $u$ changes the inputs by $h u_1, h u_2, \dots$ All these small changes [add up](math-partial-derivatives) to

$$f(x + h u) - f(x) \approx \sum_i \frac{\partial f}{\partial x_i}\, h u_i = h\; \nabla f \cdot u$$

Divide by $h$. For smooth functions this is exact in the limit.

### Three directions in one formula

$\nabla f \cdot u = \lVert \nabla f \rVert \cos \theta$, where $\theta$ is the angle between $u$ and the gradient.

- $\theta = 0$: the steepest way up. That is why gradient descent goes along $-\nabla f$: no other direction falls as fast.
- $\theta = 90$ degrees: the slope is 0. This is the contour line on a map. It stands at a right angle to the gradient.
- In between, $\cos \theta = \text{rise} / \lVert \nabla f \rVert$, with one solution on each side.

## Explanation

Along the road one climbs less per meter, and needs more meters. With a fifth of the slope, the way to the top is five times as long.

Forgetting to divide by the length is the usual mistake. The slope would double if one named the same direction by a vector twice as long.

"Steepest" depends on how one measures lengths. If one input counts in kilometers and the other in millimeters, the steepest direction is another one. Methods such as [Adam](dl-training-adam-full-update) change the measure for each weight, so they do not go along the gradient, and are often faster for it.

In a space with a million axes, there are not two directions with a given rise but a whole sphere of them.

## Afterwards

<details>
<summary>What is the slope of $f$ in the direction $u$?</summary>

$\nabla f \cdot u$, if $u$ has length 1. Otherwise divide by its length.

</details>

<details>
<summary>Why does the gradient stand at a right angle to a contour line?</summary>

Along the contour line $f$ does not change, so the dot product of its direction with the gradient is 0.

</details>

<details>
<summary>How long is the steepest slope at a point?</summary>

As long as the gradient: $\lVert \nabla f \rVert$. It is reached in the direction of the gradient.

</details>
