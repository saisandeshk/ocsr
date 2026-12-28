---
name: python-dicts-comprehensions-nesting
title: Change one setting, keep the others (nested dictionaries)
tags: [python, dictionaries, recursion]
difficulty: Intermediate
---

## Statement

The settings of a program are a dictionary with dictionaries in it. Somebody wants to change the learning rate and writes `settings | {"optimizer": {"rate": 0.01}}`. The rate is new, and everything else about the optimizer is gone. `|` and `update` look at the outermost keys only, and replace what stands there as a whole.

What was meant is a *patch*: a dictionary that holds only the differences, in the same nested form. Many web services change their data in this way, under the name JSON Merge Patch.

Write two functions.

- `apply(settings, patch)` returns the new settings. For each key of the patch: `None` removes the key. If the patch has a dictionary there, it is applied to what stood there before. Anything else replaces the old value.
- `difference(before, after)` returns the smallest patch that makes `after` out of `before`: only what has changed.

### Example

```python
settings = {"name": "test", "optimizer": {"kind": "adam", "rate": 0.1, "decay": 0}}
patch = {"optimizer": {"rate": 0.01, "decay": None}, "seed": 1}
print(settings | patch)
new = apply(settings, patch)
print(new)
print(difference(settings, new))
```

```text output
{'name': 'test', 'optimizer': {'rate': 0.01, 'decay': None}, 'seed': 1}
{'name': 'test', 'optimizer': {'kind': 'adam', 'rate': 0.01}, 'seed': 1}
{'optimizer': {'decay': None, 'rate': 0.01}, 'seed': 1}
```

### Rules

- If the patch has a dictionary where the settings have none, or something that is no dictionary, it is applied to an empty one. So a `None` never gets into the result: `apply({}, {"a": {"b": None}})` is `{"a": {}}`.
- To remove a key that is not there is no error.
- A list counts as one value and is replaced as a whole.
- `before` and `after` contain no `None`. If they are equal, the patch is `{}`. For all of them, `apply(before, difference(before, after)) == after`.
- Nothing that is passed in gets changed, at no depth.

### Hints

<details>
<summary>Hint 1: the same question one level deeper</summary>

If both sides hold a dictionary under a key, the task there is the same as the one you are solving. So let the function call itself. When does it not have to?

</details>

<details>
<summary>Hint 2: what can be in a difference?</summary>

Go through three groups of keys: those that only `before` has, those that only `after` has, and those that both have with different values. In the last group, one case goes a level deeper. Which one?

</details>

## Theory

### Shallow and deep

A dictionary holds references. `a | b` makes a new outer dictionary and copies the references of both, and for a key in both it takes the one of `b`. It does not look at what they lead to. This is called *shallow*. The same holds for `dict(a)`, `a.copy()` and `{**a, **b}`.

It has a second consequence. The inner dictionaries of the new one are those of the old one. If you write `new["optimizer"]["rate"] = 0.01` after a shallow copy, you change the old settings as well.

`apply` makes a new dictionary on each level at which something changes. The parts that the patch does not mention can be shared, since nobody changes them.

## Explanation

The two functions belong together like minus and plus: `difference(before, after)` is what has to be added. This gives a strong test that needs no expected results. Take any two nested dictionaries, compute the patch, apply it, and look whether the second one comes out.

`None` has a double role here, which is the price of this simple format. It means "remove", so no setting can have the value `null`. A second limit are lists: to change one item, the whole list has to be sent. There is another format, JSON Patch, a list of steps such as "replace at `/layers/2`". It can do both, and is harder to read.

Tools for configuration such as Hydra, Helm or Docker Compose put files together in this way: a base, and a small file on top that says what is different here. They do not all agree on lists. Some of them append, so look it up before you rely on it.

## Afterwards

<details>
<summary>What does <code>a | b</code> do with a key that has a dictionary in both?</summary>

It takes the one of `b` as a whole. Everything that stood only in the one of `a` is lost.

</details>

<details>
<summary>What is a shallow copy of a nested dictionary?</summary>

A new outer dictionary with the same inner ones. A change deep inside is seen in both.

</details>

<details>
<summary>How do you test a pair of functions such as "make a patch" and "apply a patch" without computing results by hand?</summary>

Apply the patch to the first state and look whether the second one comes out, for many random pairs.

</details>
