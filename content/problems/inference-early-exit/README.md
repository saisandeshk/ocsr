---
name: inference-early-exit
title: Stop at the first layer that is sure (early exit)
tags: [inference, efficiency]
difficulty: Intermediate
---

## Statement

"The food was great" needs no 24 layers to be recognized as praise. A network with early exits has a small classifier after some of its layers. If one of them is sure enough, its answer is taken, and the layers after it do not run. The question is what "sure enough" means: with a low threshold the network is fast and often wrong, with a high one it is slow.

There are $N$ texts and $E$ exits. `confidences`, `(N, E)`, says how sure each exit is of its answer. `correct`, `(N, E)`, holds truth values: whether this answer is right. `costs`, `(E,)`, is what it costs to run the network up to each exit.

- `exit_points(confidences, threshold)` returns `(N,)`: for each text, the first exit whose confidence is at least `threshold`. If there is none, it is the last exit.
- `accuracy_and_cost(exits, correct, costs)` returns the pair of plain numbers: the share of right answers, and the mean cost, if each text leaves at its exit.
- `cheapest_threshold(confidences, correct, costs, thresholds, min_accuracy)` returns the threshold with the lowest mean cost among those that reach at least `min_accuracy`.

### Example

Text 3 is the interesting one. The first exit is quite sure, and wrong. With the threshold 0.8 this costs one answer of four.

```python
confidences = np.array([
    [0.95, 0.97, 0.99], [0.70, 0.90, 0.95],
    [0.60, 0.65, 0.80], [0.85, 0.60, 0.90],
])
correct = np.array([[1, 1, 1], [0, 1, 1], [0, 0, 1], [0, 1, 1]], bool)
costs = np.array([1.0, 3.0, 10.0])
thresholds = [0.5, 0.8, 0.9, 1.0]
for threshold in thresholds:
    exits = exit_points(confidences, threshold)
    print(threshold, exits, accuracy_and_cost(exits, correct, costs))
print(cheapest_threshold(confidences, correct, costs, thresholds, 0.9))
```

```text output
0.5 [0 0 0 0] (0.25, 1.0)
0.8 [0 1 2 0] (0.75, 3.75)
0.9 [0 1 2 2] (1.0, 6.0)
1.0 [2 2 2 2] (1.0, 10.0)
0.9
```

### Rules

- Only the first exit that is sure enough counts, also if a later one is surer.
- `thresholds` can be in any order. If several cost the same, take the one that comes first. If none reaches `min_accuracy`, raise a `ValueError`.
- No loop over the texts. A loop over the thresholds is fine.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: the first True of a row</summary>

`argmax` finds the first `True` in a row. What does it return for a row without one? How can you make sure that there always is one, and in the right place?

</details>

<details>
<summary>Hint 2: one entry per row</summary>

You have a column number for each row. `correct[:, exits]` picks something else. What do you have to put in place of the colon?

</details>

## Explanation

`argmax` returns 0 for a row without any `True`. So the texts that no exit is sure about, the hardest ones, would leave at the first exit. Setting the last column to `True` solves it, since at the end of the network there is no other choice. The comparison makes a new array, so nothing of the caller changes.

The cost of an exit includes everything before it. Small classifiers are cheap, but not free, and a text that runs through to the end pays for each of them.

The threshold is a number that was fitted to data. Choose it on rows that nobody trained on, and measure the result on others. It also depends on whether the confidences are honest. Networks are often [surer than they are right](evaluation-calibration), and each exit in its own way. A threshold of its own for each exit helps.

The mean cost is also not yet the time. In a batch, the texts leave at different layers. If the places of those that have left stay empty until the last one is done, nothing is saved.

For language models, the same idea works for each token: many can be guessed halfway through the layers. The difficulty is that the later layers then have no entries in the [cache](inf-kv-autoregressive-cache) for this token. [Guessing with a small model](research-spec-acceptance) and checking with the large one avoids this.

## Afterwards

<details>
<summary>What is an early exit in a network?</summary>

A small classifier after a layer in the middle. If it is sure enough, its answer is taken and the other layers do not run.

</details>

<details>
<summary>What does argmax return for a row of truth values without a True?</summary>

0, the same as for a row that begins with True. One has to treat this case on its own.

</details>

<details>
<summary>Why does a lower mean cost per text not always make a batch faster?</summary>

If the batch waits for its last text, the places of those that left early stay empty.

</details>
