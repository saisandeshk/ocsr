---
name: research-lottery-remaining-fraction
title: The winning ticket (a tiny part of a network that could have learned it alone)
tags: [research, deep-learning, pruning]
difficulty: Intermediate
---

## Statement

After training, one can throw away nine of ten weights of a network, and it hardly gets worse. So why not train the small one from the beginning and save the effort? People tried, and the small ones learned badly. In 2019, Jonathan Frankle and Michael Carbin found out why. It depends on the *starting values*. If the few weights that survive are set back to exactly the numbers that they had at the start, the small network learns as well as the large one. With new random numbers in the same places, it mostly does not.

They called such a part a *winning ticket*. A large network is a pile of lottery tickets. One of them is good, and training finds out which.

The ticket is found in rounds:

1. Set all weights that are left to their starting values, and train.
2. Throw out the share of the weights that are left which have the smallest absolute value *after* the training.
3. Go on with 1.

Write two functions. All weights of the network stand in one array `w` of shape $(P,)$. A mask has the same shape, with 1 for a weight that is left and 0 for one that is gone.

- `prune(w, mask, share)` returns a new mask, in which of the $n$ weights that are left the `round(share * n)` smallest in absolute value are gone as well. Of equal ones, the first go first.
- `find_ticket(start, train, rounds, share)` does this many rounds and returns the mask. `train(w, mask)` returns the trained weights for the starting values `w`.

### Example

`train`, `loss` and `new_start` are given, for a network with 24 hidden units and 216 weights.

```python
start = new_start(0)
print("all 216 weights:", round(loss(train(start, np.ones(216))), 3))
mask = find_ticket(start, train, rounds=9, share=0.25)
print(int(mask.sum()), "of them, old start:", round(loss(train(start, mask)), 3))
new = np.array([loss(train(new_start(seed), mask)) for seed in range(100, 140)])
print(int(mask.sum()), "of them, 40 new starts: median", np.median(new).round(2),
      "and good are", np.sum(new < 0.01))
```

```text output
all 216 weights: 0.0
16 of them, old start: 0.0
16 of them, 40 new starts: median 0.58 and good are 7
```

### Rules

- Weights that are gone already do not count among the smallest, although they are 0.
- `round` is Python's own. `w`, `mask` and `start` are not changed.
- `train` is called once in each round, always with `start` itself.

### Hints

<details>
<summary>Hint 1: only those that are left</summary>

`np.flatnonzero(mask)` has the places of the weights that are left. Sort those by the size of their weights, with `kind="stable"`.

</details>

<details>
<summary>Hint 2: what goes from round to round</summary>

Only the mask. The trained weights are looked at to decide who goes, and then they are forgotten.

</details>

## Theory

### How many are left?

Each round leaves $1 - \text{share}$ of what was there. After $r$ rounds it is $(1 - \text{share})^r$: with a quarter in each of 9 rounds, $0.75^9 = 0.075$, so 16 of 216. This is why one goes in rounds. If one throws out 92 percent at once after a single training, weights go that would have become important once others were gone.

### Why do the starting values matter?

Training moves most weights only a little. A weight that starts on the right side, with the right sign, gets to a useful place. One that starts on the wrong side would have to cross 0, and often never does. With 216 weights, there are enough units that start well by chance. With 16, that would be a stroke of luck, and the search has found it by looking at the end first.

## Explanation

In the example, 16 weights with their old starting values learn the function perfectly. In the same 16 places, only one in six new starts does. So the mask alone is not the ticket. The mask *and* the starting values are.

The search does not always find one. Begin with `new_start(2)`, and the 16 weights that are left cannot learn the function either.

For large networks it did not work as described at first. There one has to set the weights back not to the very start but to the state after a few hundred steps. Until then, chance in the order of the data still decides where the training goes.

The search is expensive: nine trainings to save one. So the finding is not a method for saving time. It says something about why large networks learn so well. They need their size to find a good start, and not to represent the solution.

In practice one [prunes gradually during a single training](systems-perf-iterative-pruning-schedule).

## Afterwards

<details>
<summary>What does the lottery ticket hypothesis say?</summary>

A large network contains a small part that could have learned the task alone, if it starts with the same values. With other random values in the same places it mostly does not.

</details>

<details>
<summary>Why does one prune in several rounds and not all at once?</summary>

Which weights matter changes when others are gone. In each round the rest is trained again, and one can see who is unimportant now.

</details>
