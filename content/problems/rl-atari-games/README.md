---
name: rl-atari-games
title: Which way is the ball flying? (pictures for a player)
tags: [reinforcement-learning, vision]
difficulty: Intermediate
---

## Statement

A program is to play Atari games from the picture alone. Show it a single picture with a ball in it: it cannot say whether the ball comes or goes. Two situations that need opposite moves look the same. So the player gets the last four pictures at once.

There are more traps on the way. The old machines could draw only a few figures at a time, so in many games they are drawn in every second picture only, and the ball is missing in the others. And the pictures are larger and more colorful than a player needs.

Write three things. A raw picture has the shape $(H, W, 3)$, with whole numbers from 0 to 255 (`uint8`).

- `gray(frame)` returns the brightness $0.299 R + 0.587 G + 0.114 B$, rounded, as `uint8`, $(H, W)$.
- `shrink(image, k)` returns the mean of each block of $k \times k$ pixels, rounded, as `uint8`, $(H / k, W / k)$. $H$ and $W$ are divisible by $k$.
- A class `Eyes(n, k)` that remembers the last `n` prepared pictures:
  - `start(frame)` begins a new game: the memory is filled with `n` times the same picture.
  - `see(before, frame)` gets two raw pictures that follow each other. Of each pixel and color, the *larger* of both values counts, so that nothing is missing that was drawn in one of them. The result is turned gray and shrunk, and takes the place of the oldest picture.

  Both return the memory as an array of shape $(n, H / k, W / k)$, the oldest picture first.

### Example

A ball flies to the right in one game and to the left in the other. The last picture is the same.

```python
def frame(x):
    f = np.zeros((4, 12, 3), np.uint8)
    f[2:4, x : x + 2] = [255, 160, 40]
    return f

empty = np.zeros((4, 12, 3), np.uint8)
stacks = []
for places in ((2, 4, 6), (10, 8, 6)):
    eyes = Eyes(3, 2)
    eyes.start(frame(places[0]))
    for x in places[1:]:
        # Every second picture of the machine is empty.
        now = eyes.see(frame(x), empty)
    stacks.append(now)
print(now[-1])
print("last picture the same:", np.array_equal(stacks[0][-1], stacks[1][-1]))
for s in stacks:
    print("places of the ball:", [int(p.max(axis=0).argmax()) for p in s])
```

```text output
[[  0   0   0   0   0   0]
 [  0   0   0 175   0   0]]
last picture the same: True
places of the ball: [1, 2, 3]
places of the ball: [5, 4, 3]
```

### Rules

- Rounding is that of `np.round`. What is returned keeps its values when the next picture comes.
- `see` does not change the pictures that it gets.

### Hints

<details>
<summary>Hint 1: 255 + 1 is 0</summary>

With `uint8`, sums run over. The multiplication with 0.299 makes floats of them, and a mean over an axis does, too. At the end, round first and then go back to `uint8`.

</details>

<details>
<summary>Hint 2: blocks</summary>

`image.reshape(H // k, k, W // k, k)` has the pixels of each block on the axes 1 and 3.

</details>

## Theory

### What a state is

The theory of learning by reward assumes that the *state* says everything that matters for the future. A single picture does not: the speed is missing. Four pictures have the speed and even the acceleration in them. Where that is not enough, for example if one has to remember which door was open, one needs a network with a memory.

### Why the larger value?

A figure that is missing in a picture leaves the background there, and that is mostly dark. The larger value of two neighboring pictures has the figure, whichever of the two it was drawn in. With the mean, everything that moves would be half as bright.

## Explanation

This preparation comes from the work with which DeepMind taught a network 49 games in 2015, and nearly everybody uses it since. There, the pictures are shrunk to 84 by 84, the player decides only at every fourth picture, and the chosen move is held in between. Rewards are cut to -1, 0 and 1, since the points in one game are single ones and in another thousands.

A memory of a million such stacks would hold every picture four times. So one stores each picture once and puts the stacks together when they are needed.

Results with and without such details differ by more than most new ideas bring. Whoever compares two methods has to be sure that both see the same pictures.

## Afterwards

<details>
<summary>Why does a player that learns from pictures get several of them at once?</summary>

A single picture does not show in which direction things are moving. The last few together do.

</details>

<details>
<summary>In old games, figures are missing in every second picture. How does one deal with that?</summary>

One takes the larger value of two pictures that follow each other for each pixel. A figure is then there if it was drawn in one of them.

</details>
