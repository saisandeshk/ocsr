---
name: dl-activation-hard-sigmoid
title: Hard sigmoid, and how far off it is
tags: [deep-learning, activations]
difficulty: Beginner
---

## Statement

A sigmoid needs an exponential, which is slow on a phone and awkward for a chip that computes with 8-bit whole numbers. MobileNet uses a straight line in its place, cut off at 0 and at 1. Whoever replaces a function like this should be able to say how large the mistake is.

`hard_sigmoid(x, width=2.5)` returns, element by element, the line that reaches 0 at `-width` and 1 at `width`, and stays there:

$$y = \min\!\left( 1,\ \max\!\left( 0,\ \frac{x}{2 \cdot \text{width}} + \frac{1}{2} \right) \right)$$

`largest_gap(width=2.5)` returns one number: the largest distance between this line and the sigmoid,

$$\max_x \left|\, y(x) - \frac{1}{1 + e^{-x}} \,\right|$$

```text
 1            ________        the line
             /   . `          .  the sigmoid
           ./ `
 0 ______./
        -w    0    w
```

### Example

Of these three widths, 2 has the right slope in the middle, and 3 is the closest over all.

```python
print(hard_sigmoid(np.array([-4.0, -1.0, 0.0, 1.0, 4.0])))
print([round(largest_gap(w), 4) for w in (2, 2.5, 3)])
```

```text output
[0.  0.3 0.5 0.7 1. ]
[0.1192, 0.0759, 0.0692]
```

### Rules

- `x` may have any shape. It stays as it was.
- `width` is positive.
- `largest_gap` is right to four decimals and returns a `float`. You may look for the gap on a fine grid.

### Hints

<details>
<summary>Hint 1: two stops</summary>

Compute the line for all inputs first. Then two limits are left to apply, and NumPy has a function for a lower and an upper limit at once.

</details>

<details>
<summary>Hint 2: where to look</summary>

To the right of `width` the line stays at 1. What does the sigmoid do there, and what does the gap do?

</details>

<details>
<summary>Hint 3: the grid</summary>

So the largest gap lies between `-width` and `width`, or at one of the ends. `np.linspace` gives points that include both ends. The gap changes slowly between neighbors: how many points are enough for four decimals?

</details>

## Theory

### Why not the tangent

The slope of the sigmoid at 0 is $1/4$, and the line has the slope $1 / (2 \cdot \text{width})$. With width 2 they agree in the middle. The line then arrives at 1 when the sigmoid is only at 0.88, and is off by 0.12 there.

A wider line has a gap in two places. At its end the gap is $1 - \sigma(\text{width})$, which shrinks as the line gets wider. On the way there, the sigmoid runs above the line, and that gap grows. The best width is the one for which both are equal, at about 2.77.

## Explanation

`np.clip` applies both limits. For the gap, a grid of some ten thousand points between the ends is enough: near its largest value a curve is flat, so a point that is missed by a small step costs next to nothing.

There is no single hard sigmoid. This one, with width 2.5, was the one of Keras for years. PyTorch's `hardsigmoid` has width 3, which is $x/6 + 1/2$. A model that is moved from one library to the other gives slightly different numbers unless the width comes along.

## Afterwards

<details>
<summary>Why would you replace a sigmoid with a clipped line?</summary>

It needs no exponential, only a multiplication, an addition and two comparisons. That is fast on small processors, and works with whole numbers of 8 bits.

</details>

<details>
<summary>What gradient does a hard sigmoid give for an input beyond its width?</summary>

It is 0. The line is flat there, while the sigmoid still has a small slope. A unit that has gone that far does not come back by itself.

</details>
