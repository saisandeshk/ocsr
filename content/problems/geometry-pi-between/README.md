---
name: geometry-pi-between
title: Two numbers with pi between them, for certain (Archimedes with whole numbers)
tags: [geometry, circle, numerics]
difficulty: Advanced
---

## Statement

A polygon inside a circle is shorter than the circle, and one around it is longer. With polygons of 96 sides, Archimedes showed that $\pi$ lies between $3\frac{10}{71}$ and $3\frac17$. He rounded every root by hand, down where that was safe and up where it was not. So his result is no estimate, it is a proof. You do the same, with as many digits as somebody wants.

Take a circle with the diameter 1 and polygons with $n$ sides. Let $\alpha$ be the half of the angle under which one side is seen from the center. Two ratios are enough:

$$c = \cot \alpha, \qquad h = \sqrt{1 + c^2}$$

The way around the outer polygon has the length $\frac{n}{c}$, that around the inner one $\frac{n}{h}$, and $\pi$ lies between. For the hexagon, $n = 6$ and $c = \sqrt 3$. If you double the number of sides, the new $c$ is $c + h$.

Write the function `pi_between(doublings, digits)`. It begins with the hexagon, doubles the number of sides so many times, and returns two whole numbers `(low, high)` with

$$\text{low} \;\le\; \pi \cdot 10^{\text{digits}} \;\le\; \text{high}$$

### Example

Archimedes stopped after 4 doublings. The next line shows 30 digits. The last ones show what floats make of a formula that is right on paper: from the side $s$ of a polygon in a circle of radius 1 follows the next one, $\sqrt{2 - \sqrt{4 - s^2}}$.

```python
print(pi_between(4, 8), 3 + 10 / 71, 3 + 1 / 7)
print(*pi_between(50, 30))
s, n = 1.0, 6
for doubling in range(1, 30):
    s, n = (2 - (4 - s * s) ** 0.5) ** 0.5, 2 * n
    if doubling % 7 == 1:
        print(f"{n:10} sides: {n * s / 2:.10f}")
```

```text output
(314103193, 314271462) 3.140845070422535 3.142857142857143
3141592653589793238462643383278 3141592653589793238462643383282
        12 sides: 3.1058285412
      1536 sides: 3.1415904632
    196608 sides: 3.1415926453
  25165824 sides: 3.1430727402
3221225472 sides: 0.0000000000
```

### Rules

- Compute with whole numbers only: no floats, no `Fraction`, no `decimal`, and no stored digits of $\pi$.
- Both statements have to be true for certain. So wherever you round, round to the safe side.
- The two numbers must be close to each other. For $k$ doublings and $d$ digits, `high - low` is at most $\frac{0.5}{4^k} \cdot 10^d + 20$.
- `doublings` is 0 or more, `digits` 1 or more. Both may be several hundred.

### Hints

<details>
<summary>Hint 1: numbers with a point, stored without it</summary>

Store $c$ as a whole number that stands for $c \cdot 10^d$. The product of two such numbers has the point at another place. What is $\sqrt{1 + c^2}$, written with stored numbers? `math.isqrt` gives the whole part of a root.

</details>

<details>
<summary>Hint 2: which side is safe?</summary>

The outer polygon has the length $\frac{n}{c}$. To be sure that the result is not too small, may $c$ be too small or too large? And for the inner one, $\frac{n}{h}$? You need two versions of $c$, one that is certainly not too large and one that is certainly not too small.

</details>

<details>
<summary>Hint 3: round up</summary>

`isqrt(x) + 1` is never smaller than $\sqrt x$. `-(-a // b)` is $\frac{a}{b}$, rounded up.

</details>

## Theory

### Where the ratios come from

Draw the radius to the middle of an outer side: $\frac12$ long. Half of the side is $\frac12 \tan\alpha$, so the $n$ sides have the length $n \tan\alpha = \frac{n}{c}$. Half of an inner side is $\frac12 \sin\alpha$, and $\sin \alpha = \frac1h$, because in a right triangle with the legs 1 and $c$ the long side is $h$.

The angle $\alpha$ becomes $\frac{\alpha}{2}$ when the sides are doubled. Take the right triangle with the legs 1 and $c$. Make the leg $c$ longer by $h$. That adds a triangle with two equal sides $h$, and so two equal angles. Together they are the angle $\alpha$ of the old triangle, so each is $\frac{\alpha}{2}$. The new triangle has the legs 1 and $c + h$, and its angle is $\frac{\alpha}{2}$. So $\cot \frac\alpha2 = c + h$.

### How fast it gets better

The difference of the two lengths is $n (\tan\alpha - \sin\alpha)$, about $n \frac{\alpha^3}{2}$. With $\alpha = \frac{\pi}{n}$ this is $\frac{\pi^3}{2 n^2}$: twice as many sides, a quarter of the distance. Five doublings are three digits.

### Why floats fall apart

$c + h$ adds two positive numbers, and the relative error stays as small as it was. In $2 - \sqrt{4 - s^2}$ two numbers are subtracted that are nearly equal. For a million sides, $s^2$ is about $10^{-11}$. Next to the 4, a float keeps about five digits of it, and the subtraction brings to light what was lost. In the end, $4 - s^2$ is rounded to 4, and the side is 0.

## Explanation

The program carries two versions of $c$ all the way: one is rounded down in each step and the other one up. The true value is always between them. This is called *interval arithmetic*, and it turns a computation into a proof: whatever the rounding does, the result says how much is certain.

Both formulas are right, and one of them is useless in floats. $\sqrt{2 - \sqrt{4 - s^2}}$ can be rescued by multiplying it out to $\frac{s}{\sqrt{2 + \sqrt{4 - s^2}}}$, where nothing is subtracted from its like.

Ludolph van Ceulen used polygons with $2^{62}$ sides and found 35 digits. It took him many years, and they were put on his gravestone in Leiden. Today one uses series that give 14 digits with each term, and the record is above a hundred trillion digits.

## Afterwards

<details>
<summary>How does one get two numbers between which π lies for certain?</summary>

A polygon inside the circle is shorter, one around it is longer. All roundings go down for the first and up for the second.

</details>

<details>
<summary>What happens to the error if the number of sides is doubled?</summary>

It gets four times smaller, since it goes with 1/n².

</details>

<details>
<summary>Why does √(2 − √(4 − s²)) give nonsense for small s?</summary>

Two nearly equal numbers are subtracted. What is left are the digits in which they differ, and most of those were rounded away before.

</details>
