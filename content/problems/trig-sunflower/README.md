---
name: trig-sunflower
title: How a sunflower packs its seeds (polar coordinates and the golden angle)
tags: [trigonometry, polar coordinates, patterns]
difficulty: Beginner
---

## Statement

A sunflower grows one seed after the other, and each new one is turned by the same angle against the one before. Which angle leaves no gaps? With a tenth of a turn, the seeds would stand in ten straight rows with empty space between. The best angle is a strange number, and once it is used, spirals appear that nobody has planned.

![600 seeds with three different turns](plot.svg)

Seed number $k$ has the distance $\sqrt k$ from the center, and its direction is $k$ times `turn`, where `turn` is a fraction of a full turn. Write three functions.

- `seed(k, turn)` returns the seed as a point `(x, y)`.
- `closest(n, turn)` returns the smallest distance between any two of the seeds $1, \dots, n$.
- `arms(k, turn)` finds the two seeds among $1, \dots, k - 1$ that lie closest to seed $k$, and returns how many numbers before $k$ they are, the smaller one first. If the seeds 45 and 58 are closest to seed 66, the result is `(8, 21)`.

### Example

The golden angle is $\frac{3 - \sqrt 5}{2}$ of a turn, about 137.5°. The picture shows it on the right.

```python
golden = (3 - 5**0.5) / 2
for turn in (0.3, 1 / 3.141592653589793, golden):
    print(f"{turn:.6f} {closest(600, turn):.3f}")
print([arms(k, golden) for k in (20, 50, 100, 500, 1000)])
```

```text output
0.300000 0.205
0.318310 0.625
0.381966 1.602
[(8, 13), (13, 21), (21, 34), (34, 55), (55, 89)]
```

### Rules

- A full turn is $2\pi$. The direction 0 is that of the $x$ axis, and turns go counterclockwise.
- `n` is 2 or more and at most 600, `k` is 3 or more. All pairs may be compared.
- `closest` is compared with a tolerance of $10^{-9}$.
- `arms` returns differences of numbers, as 66 - 58 = 8, and not the numbers of the seeds themselves.
- In the tests of `arms`, the two closest seeds are always clearly closer than the third.

### Hints

<details>
<summary>Hint 1: from direction and distance to x and y</summary>

A point in the direction $\theta$ on the circle with radius 1 is $(\cos\theta, \sin\theta)$. What changes if the distance is $r$?

</details>

<details>
<summary>Hint 2: the two closest</summary>

Sort the numbers of the older seeds by their distance from seed $k$. `sorted` takes a `key`.

</details>

## Theory

### Why the root of k

The first $k$ seeds fill a disk with the radius $\sqrt k$, whose area is $\pi k$. So every seed has the same area, $\pi$, no matter whether it is near the center or at the edge. With a distance proportional to $k$, the edge would be nearly empty.

### Why this angle

If `turn` is a fraction $\frac{p}{q}$, seed $k + q$ has the same direction as seed $k$, and there are $q$ straight rows. If `turn` is only close to $\frac{p}{q}$, the rows are bent a little, and there are gaps between them all the same. With $\frac1\pi$ one sees 22 arms, because $\frac{1}{\pi}$ is so close to $\frac{7}{22}$.

So one needs a number that is badly approximated by all fractions. The error of the best fractions $\frac pq$ of a number is about $\frac{1}{c\,q^2}$. For the golden ratio and its relatives, $c$ is $\sqrt 5$, and Adolf Hurwitz proved in 1891 that no irrational number can do worse.

The best fractions of the golden angle are $\frac13, \frac25, \frac38, \frac{5}{13}, \frac{8}{21}, \dots$, with Fibonacci numbers below and above. This is why the neighbors of a seed are 8 and 13, or 21 and 34, numbers away. Each of these differences forms a family of spirals, one to the left and one to the right.

## Explanation

`seed` turns polar coordinates into $x$ and $y$: distance times cosine and distance times sine. `closest` compares all pairs, which are about 180,000 for 600 seeds. For more seeds one would sort them into the squares of a grid and look only at neighboring squares.

Compare the results: with the golden angle, the closest two seeds keep a distance of 1.6. The densest arrangement of all, in which every seed has six neighbors, would allow about 1.9 with an area of $\pi$ for each. So the simple rule loses little.

A plant does not calculate. A new bud grows where the older ones leave the most room, and this alone leads to the golden angle. Stéphane Douady and Yves Couder showed it in 1992 with drops of a magnetic fluid that push each other away.

## Afterwards

<details>
<summary>How do you turn polar coordinates (r, θ) into x and y?</summary>

x = r cos θ and y = r sin θ.

</details>

<details>
<summary>Why is the distance of seed k the root of k?</summary>

The area of a disk grows with the square of its radius. With the root, each seed gets the same area.

</details>

<details>
<summary>What is special about the golden ratio among all numbers?</summary>

No other number is so far from all fractions, measured by the size of their denominators. So nothing ever repeats, not even nearly.

</details>
