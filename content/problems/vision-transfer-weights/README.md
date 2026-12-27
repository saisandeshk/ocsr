---
name: vision-transfer-weights
title: Take over what fits, and say what did not
tags: [transfer-learning, checkpoints]
difficulty: Beginner
---

## Statement

You load the weights of a trained network into your own. Its head has 1,000 classes and yours 12, so not everything can fit, and you tell the loader to skip what does not. It runs through, the training begins, and the result is bad. The reason: in the file, every name begins with `module.`, so *nothing* fitted, and all weights were skipped in silence.

Write `take_over(source, target, least=0.5)`. Both are dictionaries from a name to an array. Return the pair `(weights, report)`:

- `weights`: a dictionary with the names of `target`, in their order. If `source` has an array with this name and this shape, a copy of it is taken. Otherwise it is a copy of the one from `target`.
- `report`: a dictionary with four sorted lists of names: `taken`, `other_shape` (in both, with different shapes), `not_in_source`, and `unused` (only in the source).

Before comparing, look for a *prefix*: if every name in `source` begins with the same piece up to the first dot, such as `module.`, and no name in `target` begins with this piece, cut it off. If `source` was not empty and less than the share `least` of the *numbers* in `target` was taken over, raise a `ValueError`.

### Example

```python
source = {"module.conv.w": np.ones((3, 3)), "module.head.w": np.ones((9, 1000))}
target = {
    "conv.w": np.zeros((3, 3)),
    "head.w": np.zeros((9, 2)),
    "head.b": np.zeros(2),
}
weights, report = take_over(source, target, least=0.3)
print({name: float(w.mean()) for name, w in weights.items()})
for kind, names in report.items():
    print(kind, names)
```

```text output
{'conv.w': 1.0, 'head.w': 0.0, 'head.b': 0.0}
taken ['conv.w']
other_shape ['head.w']
not_in_source ['head.b']
unused []
```

### Rules

- The names in the report are those without the prefix.
- One piece is cut off at most, and only once.
- The share counts numbers, not names: in the example, 9 of 29 numbers are taken, which is 31 %.
- Nothing in the result shares memory with `source` or `target`.

### Hints

<details>
<summary>Hint 1: one prefix for all</summary>

Collect the first pieces of all names in a set. If the set has a single element, there is a candidate. When may it be cut off?

</details>

<details>
<summary>Hint 2: four groups</summary>

Each name of `target` belongs to exactly one of the first three lists. The fourth one is about the names of `source` that nobody asked for.

</details>

## Theory

### Silence is the mistake

"Skip what does not fit" is a good rule for the head and a bad one for the rest. The two cases look the same to a program, unless it reports them. Three questions settle it:

- *Which names were taken?* All of the body, or nothing?
- *What has another shape?* Only the head?
- *What is unused?* If a whole block stands there, the two networks are not the same.

A limit such as "at least half" turns the worst case into an error that comes in the first second, and not after a night of training.

### Why numbers and not names

A network has as many small bias vectors as large weight tables. Taking over all bias vectors and no table would be half of the names, and almost none of the knowledge.

## Explanation

The names come from the structure of the program that saved the weights. PyTorch's `DataParallel` puts `module.` in front, `torch.compile` puts `_orig_mod.`, and Lightning `model.`. That is the most frequent reason why nothing fits.

In PyTorch, `load_state_dict(source, strict=False)` returns the missing and the unexpected names, and raises an error for different shapes. Many programs do not look at what it returns.

After loading, there is a second, independent check: run a picture through and see whether the features are those that the old network gives.

## Afterwards

<details>
<summary>What can go wrong if a loader skips everything that does not fit?</summary>

It may skip everything, for instance because all names have another prefix. The training then starts from random weights, and no message says so.

</details>

<details>
<summary>What do you look at after you have loaded weights into another network?</summary>

The lists: what was taken, what has another shape (only the head?), what is missing and what is unused. And the share of all numbers that came from the file.

</details>
