---
name: rl-tile-coding
title: Coarse grids, laid over each other (tile coding)
tags: [reinforcement-learning, estimation, features]
difficulty: Intermediate
---

## Statement

A position on a line has no number in a table. The first idea is to cut the line into tiles, with one weight for each. Wide tiles learn fast, but everything on a tile looks the same. Narrow ones are exact, but each has to be visited.

Tile coding has both. It lays several coarse grids over each other, each shifted by a little. A state lies on one tile of each grid, and its worth is the sum of their weights. Two states that are close share most of their tiles, and states far apart share none.

There are $T$ grids for a state with $D$ numbers. First bring each number to $z_j = n\, (s_j - \text{low}_j) / (\text{high}_j - \text{low}_j)$, between 0 and $n$, so that a tile has the width 1. Grid $k$ is shifted by $k/T$, and the state lies on its tile

$$c_j = \lfloor z_j + k/T \rfloor \qquad j = 0, \dots, D - 1$$

Because of the shift, a grid has $m = n + 1$ tiles along each axis, so $m^D$ in all. The tiles are numbered grid after grid, and within a grid with the last axis fastest: for $D = 2$, tile $(c_0, c_1)$ of grid $k$ has the number $k m^2 + c_0 m + c_1$.

- `active_tiles(state, low, high, n, T)` returns the numbers of the $T$ tiles, in the order of the grids. `state`, `low` and `high` are $(D,)$.
- `update(w, tiles, target, alpha)` moves the guess, the sum of `w[tiles]`, by the part `alpha` of the way to `target`. Each of the tiles gets the same share of the change. `w` is $(T m^D,)$ and is changed in place. Return the guess from before.

### Example

A line from 0 to 1. One single step at 0.5 learns the value 1 there. What do the neighbors guess after that?

```python
low, high = np.array([0.0]), np.array([1.0])
places = np.arange(3, 14) / 16
print("place       ", *(f"{x:4.2f}" for x in places))
for n, T in ((4, 1), (16, 1), (4, 4)):
    w = np.zeros(T * (n + 1))
    update(w, active_tiles(np.array([0.5]), low, high, n, T), 1.0, 1.0)
    guess = [w[active_tiles(np.array([x]), low, high, n, T)].sum() for x in places]
    print(f"{T} x {n:2} tiles", *(f"{g:4.2f}" for g in guess))
```

```text output
place        0.19 0.25 0.31 0.38 0.44 0.50 0.56 0.62 0.69 0.75 0.81
1 x  4 tiles 0.00 0.00 0.00 0.00 0.00 1.00 1.00 1.00 1.00 0.00 0.00
1 x 16 tiles 0.00 0.00 0.00 0.00 0.00 1.00 0.00 0.00 0.00 0.00 0.00
4 x  4 tiles 0.00 0.00 0.25 0.50 0.75 1.00 0.75 0.50 0.25 0.00 0.00
```

One coarse grid gives everything to the tile, and its border is an accident. One fine grid tells nobody. Four coarse ones tell the neighbors, and the nearer, the more.

### Rules

- A number of the state below `low` or above `high` counts as `low` or `high`.
- `active_tiles` returns an integer array, $(T,)$. `update` returns a `float`.
- A state exactly on a border belongs to the tile above it, as $\lfloor \cdot \rfloor$ says.

### Hints

<details>
<summary>Hint 1: from the tile along each axis to one number</summary>

Read $k, c_0, c_1, \dots$ as the digits of a number in base $m$. Begin with $k$. For each axis, multiply by $m$ and add the next digit.

</details>

<details>
<summary>Hint 2: how much does each tile get?</summary>

The guess is a sum of $T$ weights. If all of them get the same, and the sum has to change by $\alpha \cdot (\text{target} - \text{guess})$, what does one get?

</details>

## Theory

### How much two states share

Take two states on a line at the distance $d$, measured in tiles, with $d < 1$. A grid separates them if one of its borders lies between them. The borders of all grids together lie $1/T$ apart. So about $dT$ of the $T$ grids separate them, and they share the part $1 - d$ of their tiles, up to one grid.

What is learned at one place is therefore passed on to its neighbors in a triangle: all of it at the place, nothing from one tile's width on. The width of a tile says how *far* one step carries. The number of grids says how *finely* places can be told apart: $1/T$ of a tile.

### What it costs

Reading a value takes $T$ additions, however large the table is. There are no multiplications, since all features are 0 or 1. That is why the method was used on small machines, and why it is still a good first try for states of two to four numbers.

The table grows with $m^D$. With eight grids of $9 \times 9$ tiles there are 648 weights. With ten numbers in the state it would be $8 \cdot 9^{10}$, about 28 billion. Then one hashes the numbers of the tiles into a table of fixed size, or takes a network.

## Explanation

The features are a [linear value function](rl-linear-approx) with $T$ ones and otherwise zeros. Nobody writes the zeros down: the list of the ones is enough. The step size is divided by the number of the ones, so that `alpha=1` lands on the target exactly.

Here all axes are shifted by the same amount, so that the grids move along the diagonal. In two dimensions the neighbors along the diagonal then share more tiles than those across it. If that disturbs, shift the axes by different odd multiples of $k/T$, as 1 and 3.

A learner with tiles drives the [car out of the valley](rl-mountain-car).

## Afterwards

<details>
<summary>What does the width of a tile decide, and what does the number of grids?</summary>

The width decides how far a step carries to the neighbors. The number of grids decides how finely two places can be told apart, namely a tile's width divided by the number of grids.

</details>

<details>
<summary>Why is the step size divided by the number of grids?</summary>

The guess is the sum of one weight from each grid. If each weight moved by the full error, the sum would move by the error times the number of grids.

</details>

<details>
<summary>What makes tile coding cheap?</summary>

All features are 0 or 1, and exactly one in each grid is 1. So one adds up a few weights, whatever the size of the table.

</details>
