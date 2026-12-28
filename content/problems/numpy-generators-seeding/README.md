---
name: numpy-generators-seeding
title: Four workers with the same luck (random generators and seeds)
tags: [numpy, reproducibility]
difficulty: Intermediate
---

## Statement

Four processes load images and change each one a little at random: turned, cropped, darker. The program sets a seed at the start, and then starts the four. Each of them gets a copy of the random generator, in the same state. So all four turn their images by the same angles. This mistake was found in thousands of public projects, and hardly anybody had noticed: the program runs, and the network learns a little worse.

A second one belongs to it. A training is interrupted in epoch 7. To go on in the same order of the examples, one must not have to play through epochs 1 to 6 first.

Write two functions. A *generator* is what `np.random.default_rng` returns.

- `worker_rngs(seed, workers)` returns a list with one generator for each worker. They have nothing to do with each other, the same seed gives the same list, and worker `i` gets the same numbers no matter how many workers there are. `np.random.SeedSequence(seed).spawn(workers)` makes a list of seeds that have these properties.
- `shard(seed, epoch, n, worker, workers)` returns the numbers of the examples, out of $0 \dots n - 1$, that this worker has to load in this epoch, in order. For this, all examples are put into a random order that depends only on `seed` and `epoch`: the `permutation` of the generator `default_rng([seed, epoch])`. Worker 0 gets the places 0, `workers`, `2 * workers` and so on, worker 1 those behind them, and so on.

### Example

```python
import copy

rng = np.random.default_rng(0)
copies = [copy.deepcopy(rng) for _ in range(3)]
for name, rngs in (("copies", copies), ("own", worker_rngs(0, 3))):
    print(name, [r.integers(0, 360, 3).tolist() for r in rngs])
for epoch in (0, 1):
    print("epoch", epoch, [shard(5, epoch, 10, w, 3).tolist() for w in range(3)])
```

```text output
copies [[306, 229, 184], [306, 229, 184], [306, 229, 184]]
own [[288, 339, 1], [238, 243, 127], [236, 301, 166]]
epoch 0 [[7, 3, 0, 8], [6, 2, 9], [1, 4, 5]]
epoch 1 [[6, 2, 9, 1], [7, 5, 8], [4, 0, 3]]
```

### Rules

- The global generator of NumPy, the one behind `np.random.seed` and `np.random.rand`, is neither used nor changed.
- `shard` returns an array of whole numbers. If `n` is not divisible, the first workers have one example more.

### Hints

<details>
<summary>Hint 1: seeds that have children</summary>

`default_rng` takes a number, a list of numbers, or one of the seeds that `spawn` has made.

</details>

<details>
<summary>Hint 2: every third place</summary>

`order[worker::workers]` is all that is needed for the share of a worker.

</details>

## Theory

### Why not seed + worker?

`default_rng(seed + i)` for worker `i` looks good and has a hole. The run with the seed 1 has the workers 1, 2, 3, 4, and the run with the seed 2 has 2, 3, 4, 5. Three of four workers do the same in both runs. If one compares five seeds, one compares the same numbers again and again, and the results look more alike than they are.

A `SeedSequence` mixes the seed and the number of the child so that similar inputs give states that have nothing in common.

### Two kinds of randomness

What each worker draws while it works depends on how many numbers it has used so far. To go on after an interruption, one has to save its state.

The order of an epoch is better treated as a *function* of the seed and the epoch. Then there is no state. Epoch 7 can be calculated at once, on every machine, and all workers agree on it without talking to each other. PyTorch's `DistributedSampler` works like this, and whoever forgets to call its `set_epoch` gets the same order in each epoch.

## Explanation

The first line of the example shows the mistake: three workers, three times the same angles. In PyTorch, each worker of a `DataLoader` gets a seed of its own for PyTorch's generator. For NumPy's global one, that was for a long time left to the user.

A generator that is passed along as an argument is better than the global one. One sees who uses it, and a library that draws a number somewhere no longer changes the results of the rest.

The same seed gives the same numbers only with the same version of NumPy, and the same order of calls. A single additional `rng.random()` at the beginning changes everything after it. So a seed makes a run repeatable, and not comparable with a changed program.

## Afterwards

<details>
<summary>Several processes are started after the seed was set. What can go wrong with random numbers?</summary>

Each process gets a copy of the generator in the same state, and all of them draw the same numbers. Each one needs a generator of its own, for example from SeedSequence.spawn.

</details>

<details>
<summary>How can a training go on in epoch 7 with the right order of examples, without playing the first six epochs?</summary>

If the order is a function of the seed and the number of the epoch, it can be calculated at once, on each machine.

</details>
