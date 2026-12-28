---
name: python-tuples-dict-keys
title: A world without edges (tuples as keys)
tags: [python, tuples, dictionaries, sets]
difficulty: Intermediate
---

## Statement

In Conway's *game of life*, cells live on an endless grid of squares. From one generation to the next, only the number of living neighbors counts, among the eight squares around:

- A living cell with 2 or 3 living neighbors stays alive. All others die.
- An empty square with exactly 3 living neighbors comes to life.

Who stores the grid as a table has to say how large it is, and runs into its edges. Store only the living cells instead: a set of tuples `(row, column)`. Then the world has no edges, and an empty one costs nothing.

Write two functions.

- `step(alive)` returns the next generation as a new set.
- `repeats(alive, limit)` looks for a generation that was there before, exactly in the same place. The start is generation 0. It returns `(first, again)`, the numbers of the earliest two equal generations, or `None` if there is no such pair up to generation `limit`.

### Example

Five cells to begin with, and it takes 1,103 steps until nothing new happens.

```python
print(sorted(step({(0, 0), (0, 1), (0, 2)})))
print(repeats({(0, 0), (0, 1), (0, 2)}, limit=10))
alive = {(0, 1), (0, 2), (1, 0), (1, 1), (2, 1)}
for _ in range(1103):
    alive = step(alive)
rows = [row for row, _ in alive]
print(len(alive), "cells,", max(rows) - min(rows) + 1, "rows")
```

```text output
[(-1, 1), (0, 1), (1, 1)]
(0, 2)
116 cells, 525 rows
```

### Rules

- Rows and columns can be negative and as large as you like. The work depends on the number of living cells, not on how far apart they are.
- `alive` is a set of tuples and is not changed.
- An empty world repeats itself at once: `(0, 1)`.
- "Earliest" means: the first generation that equals an earlier one, together with that earlier one.

### Hints

<details>
<summary>Hint 1: turn the question around</summary>

Do not ask each square how many neighbors it has. There are endless many. Let each living cell tell its eight neighbors "you have one more", and keep the counts in a dictionary with the squares as keys. Which squares are missing in it at the end, and what happens to a living cell among them?

</details>

<details>
<summary>Hint 2: have I seen this world?</summary>

A dictionary from a generation to its number answers this at once. A set cannot be a key. A `frozenset` can.

</details>

## Theory

### Only what is there

A dictionary with tuples as keys is a *sparse* grid. It holds the squares about which there is something to say, and all others are "nothing". A table of 1,000 by 1,000 squares has a million numbers, and with 116 living cells nearly all of them are 0. The sparse one looks at no more than $8 \cdot 116$ squares in each step.

This is the same trade as with [sparse matrices](dsa-sparse-vector). It pays off while most of the grid is empty. If half of the squares are alive, an array and a convolution are far faster.

## Explanation

The counting covers both rules. Every square with at least one living neighbor is in the dictionary, and a living cell without any is not, so it dies without a special case. The condition `n == 3 or n == 2 and square in alive` is the whole game.

Tuples are good keys here because they are compared by content: `(3, 4)` made in one place finds `(3, 4)` stored in another. The same trick serves for the edges of a graph, `(from, to)`, for the pairs of a table, and for the positions in a maze.

Generations are kept as frozen sets, so the world is compared as a whole. Each generation depends only on the one before. So as soon as one comes back, everything after it repeats, with the period `again - first`.

A glider moves on for ever. It has the same *shape* every 4 steps, but not the same place, so `repeats` finds nothing. Whoever wants to recognize it moves each generation to the corner first, by subtracting the smallest row and the smallest column.

## Afterwards

<details>
<summary>How do you store a grid that has no edges and is nearly empty?</summary>

As a set of the occupied positions, or as a dictionary from positions to values, with tuples as keys. What is not in it is empty.

</details>

<details>
<summary>Why can a tuple be a key and a list not?</summary>

A tuple cannot change, so its hash stays the same. Two tuples with the same content are the same key.

</details>
