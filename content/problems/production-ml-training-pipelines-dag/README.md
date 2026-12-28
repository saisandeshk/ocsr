---
name: production-ml-training-pipelines-dag
title: Run only what has changed (a pipeline that remembers)
tags: [mlops, pipelines]
difficulty: Advanced
---

## Statement

Clean the data, build the features, train, evaluate: a training is a chain of steps, and each one takes the results of others. In the evening somebody corrects a typo in the last step. Everything runs again, for hours, though nothing has changed for the first three steps. The other way around is worse: somebody changes the cleaning, runs only the training, and reports a number that belongs to old data.

The program should know by itself what is out of date. The trick is to give each step a *key* that contains all that its result depends on: its name, its code, and the keys of the steps that it needs. If the key was seen before, the result is still right.

A step is a triple `(code, needs, run)`: a text with the version of its code, a list of the names of steps that come before it, and a function that gets their results in this order.

Write the class `Pipeline`.

- `Pipeline(steps)` takes a dictionary from name to step.
- `result(name, store)` returns the result of a step. It first gets the results of all steps that are needed for it. `store` is a dictionary that lives longer than the pipeline: from key to result. A step whose key is in there is not run.
- `key(name)` returns the key of a step, as a text. It is the SHA-256, in hexadecimal digits, of `json.dumps([name, code, keys])`, where `keys` is the list of the keys of the steps that it needs, in their order.

### Example

First everything runs. Then only the evaluation has new code, and later the cleaning. The last change gives the old text back, so everything is known again.

```python
def pipeline(clean, evaluate):
    say = lambda text, value: (print(" ", text), value)[1]
    return Pipeline({
        "clean": (clean, [], lambda: say("clean", [3, 1, 2])),
        "train": ("v1", ["clean"], lambda data: say("train", sum(data))),
        "evaluate": (evaluate, ["train"], lambda m: say("evaluate", m / 2)),
    })

store = {}
for clean, evaluate in (("v1", "v1"), ("v1", "v2"), ("v2", "v2"), ("v1", "v2")):
    print(clean, evaluate)
    pipeline(clean, evaluate).result("evaluate", store)
```

```text output
v1 v1
  clean
  train
  evaluate
v1 v2
  evaluate
v2 v2
  clean
  train
  evaluate
v1 v2
```

### Rules

- Nothing is run that is not needed: if the key of a step is in `store`, the steps before it do not have to run either, and their results need not be there.
- A step that several others need runs only once.
- There are no circles, and every name in `needs` exists.

### Hints

<details>
<summary>Hint 1: the key first</summary>

The key of a step needs only the keys of the steps before it, and not their results. So one can know whether a step has to run before anything has run.

</details>

<details>
<summary>Hint 2: when are the others asked?</summary>

Only if the key is not in the store. If you get the results of the earlier steps before you look, steps run that nobody needs.

</details>

## Theory

### A change travels downward

If the code of one step changes, so does its key, and so do the keys of all steps that come after it, since each contains the keys before it. The steps beside it and before it keep theirs. Nobody has to say what depends on what a second time.

It also works backward in time. The old text gives the old key, and the old result is still in the store. So one can go back and forth between two versions, and pays for each of them once.

### What must be in the key

Everything that can change the result. The name is in it because two steps may both have the version `v1`, and must not be taken for each other. The code is only a part of it as well: the version of the libraries, the settings, the random seed, and for the first step the data themselves, by their [hash](production-ml-dataset-versioning-hashing). What is forgotten here is the kind of mistake that takes a week to find, since the pipeline says that all is up to date.

## Explanation

`key` is called for the same step again and again, and that costs little here. For large pipelines, one remembers the keys.

The first part of the idea is as old as `make`, which compares the dates of files. Dates are a weak sign: a file that is written again with the same content counts as new, and one that was copied from an old backup counts as old. Hashes of the content have neither trouble. Bazel, DVC, Docker and Nix all work with keys of this kind.

A step has to give the same result for the same key. A training on a graphics card with another order of additions does not quite do that. The stored result is then *one* right result, and for most purposes that is what one wants.

## Afterwards

<details>
<summary>How does a pipeline know which steps have to run again after a change?</summary>

Each step has a key made of its name, its code and the keys of the steps it needs. A change alters the keys of all steps that come after it, and only those.

</details>

<details>
<summary>What happens if something that influences the result is not in the key?</summary>

The step is not run again although it should be, and an old result is taken for a new one. Nothing gives a warning.

</details>
