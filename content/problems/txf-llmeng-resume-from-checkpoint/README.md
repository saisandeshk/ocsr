---
name: txf-llmeng-resume-from-checkpoint
title: Go on at the right page
tags: [training, data]
difficulty: Intermediate
---

## Statement

A training on 200 million texts stops after 40 % of the first epoch. The weights were saved, and so was the [state of the optimizer](production-ml-reproducibility-seeding). It goes on, and begins with the first text again. The model now reads 40 % of the data twice and the rest perhaps never. Nobody notices, except that the training loss is suddenly suspiciously low.

The place in the data belongs into the checkpoint. It must be small: nobody wants to save the order of 200 million texts.

Write the class `Pages(n, batch, seed)`, an endless iterator over batches of row numbers.

- Each epoch goes through all $n$ rows once, in a new random order: that of epoch $e$ is `np.random.default_rng([seed, e]).permutation(n)`, for $e = 0, 1, 2, \ldots$
- `next(pages)` gives the next `batch` numbers as an array. When the epoch has fewer left, the batch is filled up with the beginning of the next epoch.
- `pages.state()` returns a dictionary of whole numbers that says where it stands, and `pages.load(state)` puts any `Pages` with the same `n`, `batch` and `seed` to this place. After that, it gives the same batches as the other one would have.

### Example

```python
one = Pages(n=10, batch=4, seed=0)
for _ in range(4):
    print(next(one))
two = Pages(n=10, batch=4, seed=0)
two.load(one.state())
print(next(one), next(two), one.state())
```

```text output
[4 6 2 7]
[3 5 9 0]
[8 1 9 1]
[3 8 7 6]
[0 4 2 5] [0 4 2 5] {'epoch': 1, 'done': 10}
```

### Rules

- The state has the keys `"epoch"` and `"done"`, how many rows of this epoch have been given out. All values are plain `int`s, so that it can be written as JSON.
- When an epoch is used up exactly, the state may name either the end of this epoch or the beginning of the next one.
- `batch` can be larger than `n`.
- The order of an epoch must not depend on what happened before, such as how often `state` was called.

### Hints

<details>
<summary>Hint 1: two numbers are enough</summary>

The order of an epoch follows from the seed and the number of the epoch. So it can be made again at any time. What else does one need to know to go on?

</details>

<details>
<summary>Hint 2: a batch over the border</summary>

Take what the epoch still has, at most `batch` numbers. If that is not enough, go to the next epoch and take the rest from there. A loop handles any size.

</details>

## Theory

### An order that can be made again

With a single generator for all epochs, the order of epoch 7 depends on everything that was drawn before. To come back to it, one would have to save the state of the generator, or run through all epochs again. With a generator for *each* epoch, whose seed is the pair (seed, epoch), any epoch can be reached directly.

This is a pattern for many places: let every random decision follow from a seed and a name, such as "epoch 7", "row 12,345", or "layer 3". Then nothing depends on the order in which things happen, and any number of machines can compute the same thing without talking to each other.

### For very large data

A permutation of 200 million numbers takes 1.6 GB. Large trainings therefore store the data already shuffled, cut into files, and shuffle only the order of the files and a window of rows. Then the state is: the epoch, the number of the file, and the place in it.

## Explanation

`__next__` moves on in a loop and joins the pieces. The order of the present epoch is kept, so that it is not computed for each batch, and `load` makes it again.

With several GPUs, each takes its own share of every batch, for instance the rows `rank`, `rank + size`, …. The state stays the same for all. If it were kept per GPU, one could not go on with another number of them.

A cheap test finds a forgotten place: train 100 steps in one go, and 60 and 40 with a stop in between, and compare the losses of the last step.

## Afterwards

<details>
<summary>What belongs into a checkpoint so that a training goes on at the right place in the data?</summary>

The number of the epoch and how many rows of it have been used. The order itself can be made again from the seed and the epoch.

</details>

<details>
<summary>Why does each epoch get a random generator of its own, with a seed made of two numbers?</summary>

Then its order does not depend on what was drawn before, and any epoch can be reached directly, by any machine.

</details>
