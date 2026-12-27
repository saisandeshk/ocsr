---
name: dl-training-dataset-dataloader
title: A new order in every epoch
tags: [deep-learning, training, data]
difficulty: Intermediate
---

## Statement

Between a pile of examples and a training loop stand two small classes. The dataset knows how to get one example. The loader puts examples together into batches, in a new random order for every pass through the data. With a seed, a second run of the program has to see exactly the same orders. Getting both at once is the point of this problem.

**`ArrayDataset(features, targets)`** holds two arrays with one row for each example.

- `len(dataset)` is the number of examples.
- `dataset[i]` returns the pair `(features[i], targets[i])`.

**`DataLoader(dataset, batch_size, shuffle=False, seed=None)`** can be walked through with `for`, as often as you like.

- Each pass gives pairs `(batch_x, batch_y)`, in which the examples are stacked along a new first axis. Every example comes once. The last batch is smaller if the numbers do not divide.
- With `shuffle=True` every pass has a new random order. Two loaders with the same seed give the same orders, pass by pass.
- `len(loader)` is the number of batches in a pass.

### Example

Two passes with a seed: the orders differ. A second loader with the same seed begins with the same order again.

```python
data = ArrayDataset(np.arange(5) * 10.0, np.arange(5))
loader = DataLoader(data, batch_size=2, shuffle=True, seed=0)
print(len(loader), [y.tolist() for x, y in loader])
print(len(loader), [y.tolist() for x, y in loader])
again = DataLoader(data, batch_size=2, shuffle=True, seed=0)
print(len(again), [y.tolist() for x, y in again])
```

```text output
3 [[2, 4], [3, 0], [1]]
3 [[4, 1], [2, 0], [3]]
3 [[2, 4], [3, 0], [1]]
```

### Rules

- The loader asks the dataset only for `len(dataset)` and `dataset[i]`, so it works with any class that has these two.
- An example is fetched when its batch is due, and not before.
- All random numbers come from a generator made from `seed`, and not from `np.random` itself.

### Hints

<details>
<summary>Hint 1: a class for a for loop</summary>

`for batch in loader` calls `loader.__iter__()`. If this method contains `yield`, you write it like a function that hands out one batch after the other.

</details>

<details>
<summary>Hint 2: when is the generator made</summary>

A generator made from the same seed always starts with the same order. How often does `__iter__` run, and how often `__init__`? Which of them should make it?

</details>

<details>
<summary>Hint 3: shuffle the numbers, not the data</summary>

Bring the numbers from 0 to `len(dataset) - 1` into an order first. Then cut that list into pieces of `batch_size`, and fetch the examples for one piece at a time. A slice that reaches past the end is no error.

</details>

## Explanation

The random generator belongs to the loader and is made once. Every pass takes the next order from it, so the orders differ from each other, and the whole sequence depends only on the seed. A generator made inside `__iter__` looks right in every test that walks through the data once. But then each epoch has the same order, the same examples meet in the same batches every time, and shuffling has lost most of its use.

Only the numbers of the examples are shuffled. Features and targets are fetched with the same number and cannot get apart, and a dataset of a million images on a disk never has to be in memory.

`torch.utils.data.DataLoader` works this way, with worker processes that fetch batches ahead of time. For training on several machines its `DistributedSampler` shuffles by seed and epoch, and you have to tell it the epoch with `sampler.set_epoch(epoch)`. If you forget, you have exactly the mistake above: the same order in every epoch.

## Afterwards

<details>
<summary>A loader makes its generator from the seed at the start of every pass. What is wrong with that?</summary>

Every epoch has the same order. Make the generator once, in the constructor, and take a new order from it in each pass.

</details>

<details>
<summary>What does `DistributedSampler.set_epoch(epoch)` do, and what happens without it?</summary>

It mixes the epoch into the seed of the shuffling. Without it, every epoch uses the same order.

</details>

<details>
<summary>What does a dataset need so that a loader can work with it?</summary>

A length, and one example for each index. How the examples are stored is its own affair.

</details>
