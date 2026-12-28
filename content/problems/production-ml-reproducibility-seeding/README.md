---
name: production-ml-reproducibility-seeding
title: Stop, and go on as if nothing had happened
tags: [training, reproducibility]
difficulty: Intermediate
---

## Statement

A training run is interrupted after 300 of 1,000 steps. You load the weights that it had saved and train the other 700. The result is not the one that you would have got without the interruption, and nobody can tell which difference comes from your new idea and which from the restart. The weights are not everything that a run remembers.

The starter has a small run in the class `Run`: a linear model that learns by gradient descent with momentum, on batches that are drawn at random. Each call of `step()` changes something. Write

- `save(run)`: everything that the run needs to go on, as a text in JSON.
- `load(text, X, y)`: a new `Run` on the same data, that goes on exactly where the other one was.

Exactly means: after any number of further steps, both runs have the same weights, bit for bit.

### Example

```python
rng = np.random.default_rng(0)
X = rng.normal(size=(200, 3))
y = X @ [1.0, -2.0, 0.5] + rng.normal(size=200)
one = Run(X, y, seed=1)
for _ in range(1000):
    one.step()
two = Run(X, y, seed=1)
for _ in range(300):
    two.step()
two = load(save(two), X, y)
for _ in range(700):
    two.step()
print(one.w.round(4), np.array_equal(one.w, two.w), two.steps)
```

```text output
[ 0.8813 -2.0449  0.5259] True 1000
```

### Rules

- `save` returns a `str` that `json.loads` can read, and does not change the run.
- `load` does not depend on anything but its three arguments. It also works in another program, on another day.
- A generator of NumPy has its whole state in `rng.bit_generator.state`: a dictionary of texts and integers. You can read it and assign to it.

### Hints

<details>
<summary>Hint 1: what does a step read and write?</summary>

Go through `step()` line by line, and note every attribute that it changes. Each of them has to be saved.

</details>

<details>
<summary>Hint 2: arrays in JSON</summary>

JSON knows lists and numbers, but no arrays. `a.tolist()` gives a list of Python floats. Does writing a float as a text lose digits? Python writes as many as it takes to read back the same number.

</details>

## Theory

### What a run remembers

| | Without it |
| --- | --- |
| the weights | nothing is left |
| the state of the optimizer (here the momentum) | the first steps after the restart go in another direction |
| the state of the random numbers | other batches come, and other dropout |
| the number of steps | the learning rate, which falls with the steps, starts at the top again |

Starting the generator with the old seed is not enough. It would begin at the first number again, and the run would see the batches of its first 300 steps a second time.

### A seed is a beginning, a state is a place

A generator is a machine with a hidden number that changes with each draw. The seed says where it starts. The state says where it is now. To go on, you need the state.

## Explanation

`load` makes a run in the usual way, with any seed, and then overwrites everything that `save` had written down. That way, both functions name the same four things, and a missing one stands out.

A test for this belongs into every training program: run 20 steps in one go, run 8 and 12 with a save in between, and compare the bits. It finds a forgotten state in a second, and it finds the next one when somebody adds a feature.

With several workers and a GPU there is more to save: the generator of each worker, the place in the data, the scale of the mixed precision. And some GPU operations add up in an order that changes from run to run, unless you ask for the slower, fixed one.

## Afterwards

<details>
<summary>What belongs into a checkpoint besides the weights?</summary>

The state of the optimizer, the number of steps (for the schedule), the state of all random number generators, and the place in the data.

</details>

<details>
<summary>Why is it not enough to start the generator with the same seed after a restart?</summary>

It would begin with its first number again. The run needs the state in which the generator was when it stopped.

</details>
