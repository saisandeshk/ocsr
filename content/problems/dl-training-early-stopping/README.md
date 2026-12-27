---
name: dl-training-early-stopping
title: Stop in time, and keep the best weights
tags: [deep-learning, regularization, training]
difficulty: Intermediate
---

## Statement

The loss on the training data falls for as long as you train. The loss on data that was held back falls, reaches its lowest point, and rises again when the network starts to learn its examples by heart. You want the weights from the lowest point. But the loss is noisy, and you only know that it was the lowest once a few more epochs have not done better.

Write the class `EarlyStopping`.

`EarlyStopping(patience=5, min_delta=0.0)` begins with these attributes:

| | meaning | at first |
| --- | --- | --- |
| `best_loss` | the lowest loss so far | infinity |
| `best_state` | the weights that belong to it | `None` |
| `counter` | epochs in a row without improvement | 0 |
| `should_stop` | whether to stop | `False` |

`step(val_loss, state=None)` is called after every epoch and returns `should_stop`.

- The loss is an improvement if it is lower than `best_loss` by more than `min_delta`. Then it becomes `best_loss`, `state` is kept as `best_state`, and `counter` returns to 0.
- Otherwise `counter` grows by 1. When it reaches `patience`, `should_stop` becomes `True` and stays so.

### Example

The loss is lowest in the third epoch. Two epochs later the patience is used up, and the weight from the third epoch is still there.

```python
stopper = EarlyStopping(patience=2)
weights = {"w": np.zeros(1)}
for loss in [0.9, 0.5, 0.3, 0.4, 0.35]:
    weights["w"] += 1.0
    print(loss, weights["w"], stopper.step(loss, weights))
print(stopper.best_loss, stopper.best_state)
```

```text output
0.9 [1.] False
0.5 [2.] False
0.3 [3.] False
0.4 [4.] False
0.35 [5.] True
0.3 {'w': array([3.])}
```

### Rules

- `state` can be anything that holds weights: an array, a list, a dictionary of arrays, or dictionaries within it. Training goes on after `step` and changes those arrays in place. `best_state` must not change with them.
- A loss that is not a number (`nan`) is never an improvement, not even in the first epoch.
- `patience` is at least 1.

### Hints

<details>
<summary>Hint 1: two cases</summary>

Every call either finds an improvement or does not. Write down for each case which attributes change.

</details>

<details>
<summary>Hint 2: what is kept</summary>

`self.best_state = state` gives the same object a second name. In the example above, what does `stopper.best_state["w"]` show after two more epochs? And does `dict(state)` help?

</details>

<details>
<summary>Hint 3: comparing with nan</summary>

In Python, `nan < 3` is false, and so is `nan > 3`, and `not nan > 3` is true. Which way of asking "is this better?" gives the right answer for `nan` with no extra check?

</details>

## Explanation

Starting with infinity spares a special case for the first epoch: every ordinary loss is lower. It also deals with `nan`, for which every comparison is false. If the first loss were taken without a comparison, a `nan` would become the best loss, and nothing after it could ever be better.

`copy.deepcopy` copies the arrays inside the dictionary too. `dict(state)` makes a new dictionary with the old arrays in it, and an optimizer that writes `w -= lr * g` changes them. You then restore the last weights in the belief that they are the best ones, and nothing tells you.

This happens in PyTorch as well. `model.state_dict()` returns the tensors of the model itself and no copies. Keep `copy.deepcopy(model.state_dict())`, or save it to a file.

For large models a copy after every improvement is expensive. There you write checkpoints at intervals and choose the best one afterwards.

## Afterwards

<details>
<summary>You keep `best = model.state_dict()` at the best epoch and train on. What do you have at the end?</summary>

The last weights. The dictionary refers to the tensors of the model, which the optimizer changes in place. A deep copy keeps the best ones.

</details>

<details>
<summary>Why do you not stop at the first epoch that is worse?</summary>

The loss is noisy. One worse epoch says little, so you wait for `patience` epochs in a row and go back to the best weights.

</details>

<details>
<summary>On which data is the loss measured that decides about stopping?</summary>

On data held back for validation. The loss on the training data falls on, and the test data must play no part in any decision.

</details>
