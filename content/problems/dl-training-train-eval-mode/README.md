---
name: dl-training-train-eval-mode
title: A switch that reaches every layer
tags: [deep-learning, training, software]
difficulty: Intermediate
---

## Statement

Dropout and batch normalization behave differently in training and in use. Each layer looks at its own flag, `self.training`, and `model.eval()` has to flip that flag in all of them, however deep they are. Whoever measures a model in the middle of training has a second duty: to put everything back as it was.

**The switch.** `TrainableModule` is a [module](dl-training-module-base-class) with an attribute `training`, which is `True` at first.

- `train(mode=True)` sets `training` to `mode`, in this module and in all modules below it, and returns the module itself.
- `eval()` does the same with `False`.

**The way back.** `evaluating(model)` is a context manager. Inside the `with` block the whole model is in evaluation mode. After it, every module has the mode that it had before.

```text
                     before     inside     after
model                True       False      True
├── backbone         False      False      False     frozen on purpose
└── head             True       False      True
```

### Example

The picture above. A plain `model.train()` at the end would have woken up the frozen part.

```python
model, backbone, head = (TrainableModule() for _ in range(3))
model.register_module("backbone", backbone)
model.register_module("head", head)
backbone.eval()

modes = lambda: [m.training for m in (model, backbone, head)]
with evaluating(model) as m:
    print(modes(), m is model)
print(modes())
```

```text output
[False, False, False] True
[True, False, True]
```

### Rules

- `Module` comes with the starter. It keeps the children in the dictionary `self._modules`, and all of them are of the type `TrainableModule` here.
- `with evaluating(model) as m` gives you the model as `m`.
- The modes come back even if an error is raised inside the block. The error itself goes on to the caller.

### Hints

<details>
<summary>Hint 1: who flips the children</summary>

A module can set its own flag, and it knows its children. The children have a method `train` as well. Does the module need to know how deep they go?

</details>

<details>
<summary>Hint 2: what to remember</summary>

Before you switch, note down every module below the model together with its mode. A function that walks through the tree and hands out one module after the other helps with this.

</details>

<details>
<summary>Hint 3: before and after a block</summary>

`contextlib.contextmanager` turns a function with one `yield` into a context manager: what stands before the `yield` runs at the start of the block, and what stands after it at the end. Which statement of Python runs its last part in any case, error or not?

</details>

## Explanation

`train` is a method that calls itself on the children, and `eval` is `train(False)`. Returning `self` allows `model = Net().eval()`.

`evaluating` stores pairs of module and mode. One boolean for the whole model is not enough: people freeze a part of a network by setting it to evaluation mode, often because its batch normalization should keep its old statistics. A `model.train()` after each validation undoes this without a word, and the frozen layers start to drift.

The `finally` matters in a notebook. If the evaluation fails or you interrupt it, the model would otherwise stay in evaluation mode, and the next training runs without dropout.

Note what `model.eval()` does not do in PyTorch: gradients are still recorded. That is a second switch, `torch.no_grad()`, and for validation you want both.

## Afterwards

<details>
<summary>What does `model.eval()` change, and what not?</summary>

It sets `training` to `False` in every module, so dropout passes everything and batch normalization uses its stored statistics. It does not switch gradients off. `torch.no_grad()` does that.

</details>

<details>
<summary>You froze a part of a network with `backbone.eval()`, and call `model.train()` after each validation. What happens?</summary>

The frozen part goes back to training mode, and its batch normalization updates its statistics again. Restore the mode of each module, or call `backbone.eval()` again.

</details>
