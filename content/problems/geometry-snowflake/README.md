---
name: geometry-snowflake
title: An endless line around a small area (Koch's snowflake)
tags: [geometry, similarity, fractals]
difficulty: Intermediate
---

## Statement

How long is the coast of Norway? It depends on your ruler. With a shorter one you follow more of the bays, and the length grows, without end. In 1904 Helge von Koch drew a line for which one can compute this. Take a triangle with three equal sides. Cut each side into three equal parts and replace the middle one by two sides of a small triangle that points outward. Then do the same with every side of the new shape, and so on.

![The first four shapes](plot.svg)

A shape is a list of its corners, tuples of two floats, in counterclockwise order. The last corner is joined to the first one. Write four functions.

- `refine(corners)` returns the corners after one step, again in counterclockwise order: for each side its first corner, and then the three new ones. So the list is four times as long.
- `length(corners)` returns the length of the line around the shape.
- `area(corners)` returns the area inside, from the coordinates $(x_i, y_i)$:

$$A = \frac12 \sum_i \left( x_i\, y_{i+1} - x_{i+1}\, y_i \right)$$

- `dimension(pieces, scale)` returns the $D$ with $\text{scale}^D = \text{pieces}$. That is the dimension of a shape made of so many copies of itself, each `scale` times smaller.

### Example

Six steps, measured against the triangle at the beginning. Then the dimensions of a line, of a square, and of one side of the snowflake.

```python
shape = [(0.0, 0.0), (1.0, 0.0), (0.5, 3**0.5 / 2)]
long, large = length(shape), area(shape)
for step in range(7):
    print(step, len(shape), f"{length(shape) / long:.3f} {area(shape) / large:.4f}")
    shape = refine(shape)
print(dimension(3, 3), dimension(9, 3), round(dimension(4, 3), 4))
```

```text output
0 3 1.000 1.0000
1 12 1.333 1.3333
2 48 1.778 1.4815
3 192 2.370 1.5473
4 768 3.160 1.5766
5 3072 4.214 1.5896
6 12288 5.619 1.5954
1.0 2.0 1.2619
```

### Rules

- After the last corner comes the first one, in all functions.
- The first corner of `refine(corners)` is the first one of `corners`, and the new corners of a side stand between its two ends, in the order of the way.
- `refine` works for every shape whose corners are in counterclockwise order, not only for the triangle.
- `corners` is not changed. Results are compared with a relative error of $10^{-9}$.

### Hints

<details>
<summary>Hint 1: which way is outward?</summary>

If you walk around the shape counterclockwise, the inside is on your left. So at the first third you turn to the right, and at the tip to the left.

</details>

<details>
<summary>Hint 2: the tip</summary>

Let $d$ be the way from the first new corner to the third one, a third of the side. The tip is the first new corner plus $d$, turned by 60° to the right. A turn by the angle $\alpha$ takes $(x, y)$ to $(x \cos\alpha - y \sin\alpha,\ x \sin\alpha + y \cos\alpha)$, and to the right means that $\alpha$ is negative.

</details>

<details>
<summary>Hint 3: the exponent</summary>

You look for $D$ in $3^D = 4$. What is the name of the function that undoes a power?

</details>

## Theory

### The length has no end, and the area has one

In each step, every side becomes four sides of a third of its length. So the length is multiplied by $\frac43$ each time, and exceeds every limit.

The area grows by small triangles. Let the first one have the area 1. In step $n$ one adds $3 \cdot 4^{n-1}$ triangles, each $9^n$ times smaller than the first one, because an area shrinks with the *square* of the length. That is $\frac{3}{4} \left( \frac{4}{9} \right)^n$, and the sum over all steps is

$$1 + \frac34 \cdot \frac{4/9}{1 - 4/9} = 1 + \frac35 = \frac85$$

So an endless line encloses a finite area. You could fill the shape with paint, and never paint its edge.

### Copies of itself

A line that is made three times smaller fits 3 times into the old one, a square 9 times, a cube 27 times. These numbers are $3^1$, $3^2$ and $3^3$, and the exponent is what we call dimension. One side of the snowflake consists of 4 copies, each three times smaller. So its dimension is the $D$ with $3^D = 4$, about 1.26: more than a line and less than an area.

## Explanation

The formula for the area adds up triangles between the origin and each side. Those that lie outside are counted twice with opposite signs, so it does not matter where the shape lies. For corners in clockwise order the result is negative. This is how programs find out in which direction a shape was drawn.

The number of corners is $3 \cdot 4^n$, so 12 steps are 50 million corners. Nobody needs them: for a screen of 2,000 pixels, 7 steps are enough, because the sides are then smaller than a pixel.

Real coasts behave in a similar way between a kilometer and a few hundred of them. For the west coast of Great Britain, one has measured a dimension of about 1.25, for that of South Africa nearly 1. This is from a paper by Benoit Mandelbrot of 1967, "How long is the coast of Britain?", and it uses older measurements of Lewis Fry Richardson. Lungs and trees use the same thing to fit a large surface into a small volume.

## Afterwards

<details>
<summary>A shape is made k times larger. What happens to its lengths, areas and volumes?</summary>

They are multiplied by k, k² and k³.

</details>

<details>
<summary>How can an infinitely long line enclose a finite area?</summary>

In each step the length is multiplied by 4/3. The areas that are added shrink by 4/9 each time, and such a sum stays finite.

</details>

<details>
<summary>What does it mean that a line has the dimension 1.26?</summary>

It consists of 4 copies of itself that are 3 times smaller, and 3 to the power of 1.26 is 4. For an ordinary line there would be 3 copies, for an area 9.

</details>
