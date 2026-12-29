---
name: group-painted-cube
title: How many ways are there to paint a cube? (counting up to symmetry)
tags: [groups, combinatorics, symmetry]
difficulty: Intermediate
---

## Statement

Paint each face of a cube red, green or blue. There are $3^6 = 729$ ways, but many of them are the same cube, only turned. How many different cubes are there really? One could divide by the 24 ways to turn a cube, but 729 is not divisible by 24. The right answer is an average.

A turn is a permutation of the places: a tuple `g` that says that after the turn, the color at place `i` is the one that was at place `g[i]`. Two paintings count as the same if a turn of the group carries one to the other. The number of different ones is

$$\frac{1}{|G|} \sum_{g \in G} k^{c(g)}$$

where $k$ is the number of colors and $c(g)$ the number of cycles of $g$. Write three functions.

- `cube()` returns the list of all turns of a cube, as permutations of its faces. The faces have the numbers 0 top, 1 bottom, 2 front, 3 back, 4 left, 5 right.
- `paintings(group, colors)` returns how many different paintings there are with at most so many colors.
- `necklaces(beads, colors)` returns how many different necklaces there are. A necklace is a closed ring. It can be turned, and it can be turned over.

### Example

Two quarter turns are enough to make all others. With two colors there are ten cubes.

```python
turns = cube()
print(len(turns), turns.count((0, 1, 2, 3, 4, 5)))
print([paintings(turns, k) for k in range(1, 7)])
print(necklaces(3, 2), necklaces(6, 2), necklaces(6, 3), necklaces(100, 5) > 10**67)
```

```text output
24 1
[1, 10, 57, 240, 800, 2226]
4 13 92 True
```

### Rules

- The turns of `cube` are those that one can really do with a cube in the hand: 24, each listed once as a tuple. A reflection in a mirror is not among them.
- `group` is a list of tuples that form a group.
- "At most so many colors": not every color has to be used.
- Results are exact, of the type `int`. `beads` goes up to 200. For one and for two beads, turning a necklace over gives nothing new, and the formula still holds with all $2n$ motions.

### Hints

<details>
<summary>Hint 1: from two turns to 24</summary>

Write down a quarter turn around the vertical axis: top and bottom stay, and the four sides move in a circle. Then one around another axis. Combine what you have until nothing new appears.

</details>

<details>
<summary>Hint 2: which paintings look the same after a turn?</summary>

If a turn moves the color from place to place in a cycle, and the painting looks as before, what is true for the colors in this cycle?

</details>

<details>
<summary>Hint 3: the necklace</summary>

Number the beads around the ring. A turn moves bead $i$ to $i + r$. What does turning over do with the numbers?

</details>

## Theory

### Counting pairs in two ways

Count the pairs $(g, x)$ of a turn $g$ and a painting $x$ that looks the same after $g$.

*Turn by turn:* $x$ looks the same after $g$ if the color is constant along each cycle of $g$. So there is one free choice for each cycle, $k^{c(g)}$ in all.

*Painting by painting:* let $S$ be the set of turns after which $x$ looks the same. It is a group inside of $G$. Two turns $g$ and $h$ carry $x$ to the same painting if and only if they differ by an element of $S$, that is, if they lie in the same coset. So the number of different paintings that come from $x$ by turning is $\frac{|G|}{|S|}$. Each of these paintings has the same class, so its own set of turns has the same size $|S|$. Now add up: $\frac{|G|}{|S|}$ paintings, each with $|S|$ turns, give exactly $|G|$. So each class of equal cubes contributes $|G|$ pairs, however large the class is.

The number of pairs is therefore $|G|$ times the number of classes. Divide by $|G|$, and the formula is there.

### The 24 turns of the cube

| turn | how many | cycles of the faces |
| --- | --- | --- |
| none | 1 | 6 |
| a quarter around an axis through two faces | 6 | 3 |
| a half around such an axis | 3 | 4 |
| a third around an axis through two corners | 8 | 2 |
| a half around an axis through two edges | 6 | 3 |

So the number of cubes is $\frac{1}{24}\left(k^6 + 3k^4 + 12k^3 + 8k^2\right)$. For $k = 3$ it is $\frac{729 + 243 + 324 + 72}{24} = 57$.

## Explanation

`cube` does not need the table. It takes two quarter turns and combines them until nothing new appears, and finds 24. A cube has 6 faces that can be on top, and then 4 directions for the front, so the number is right.

Dividing 729 by 24 is wrong because of the symmetric cubes. A red cube is alone in its class, where a cube without any symmetry has 24 equal ones. The formula repairs this: paintings with a symmetry are counted for several turns.

The formula is called Burnside's lemma, although William Burnside said himself that he took it from others, among them Cauchy and Frobenius. Georg Pólya extended it in 1937 to count chemical compounds: how many different molecules are there, if atoms are put to the corners of a given frame?

## Afterwards

<details>
<summary>How many different paintings are there up to symmetry?</summary>

As many as the average number of paintings that look the same after a turn, taken over all turns of the group.

</details>

<details>
<summary>How many paintings with k colors look the same after a given permutation?</summary>

k to the power of its number of cycles. Along each cycle, all places need the same color.

</details>

<details>
<summary>How many ways are there to turn a cube?</summary>

24: six faces can be on top, and for each there are four directions.

</details>
