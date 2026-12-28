---
name: production-ml-experiment-tracking
title: Which change has helped? (runs that differ in one thing)
tags: [mlops, experiments]
difficulty: Intermediate
---

## Statement

After a month there are sixty runs of training in the list, each with its settings and its score. Somebody says that the larger batch was better, since the best run had it. But the best run also had another learning rate and trained for longer. Two runs tell something about a setting only if they are the same in everything else.

Each run is a dictionary `{"settings": {...}, "seed": 1, "score": 81}`. Runs with the same settings and different seeds are repeats of each other.

Write `effect(runs, name)`. Put runs into a group if they are the same in all settings except `name`. For each group in which `name` has at least two different values, the result has one dictionary. It leads from each of these values to a triple: the lowest score, the mean and the highest score of the runs with this value.

The groups are in the order in which their first runs stand in the list, and the values in the order in which they first come up in the group.

### Example

```python
def run(score, seed=1, **settings):
    return {"settings": settings, "seed": seed, "score": score}

runs = [run(81, batch=32, lr=0.1), run(83, 2, batch=32, lr=0.1),
        run(80, batch=128, lr=0.1), run(86, 2, batch=128, lr=0.1),
        run(74, batch=32, lr=0.3), run(91, batch=128, lr=0.4, warmup=500)]
print(max(runs, key=lambda r: r["score"])["settings"])
print(effect(runs, "batch"))
print(effect(runs, "lr"))
print(effect(runs, "warmup"))
```

```text output
{'batch': 128, 'lr': 0.4, 'warmup': 500}
[{32: (81, 82.0, 83), 128: (80, 83.0, 86)}]
[{0.1: (81, 82.0, 83), 0.3: (74, 74.0, 74)}]
[]
```

### Rules

- A setting that a run does not have counts as `None`. Old runs do not have settings that were added later.
- The seed and the score are no settings, and the order of the settings in a dictionary does not matter.
- The values of `name` are numbers, texts, truth values or `None`. Other settings can also be lists or dictionaries.
- The runs are not changed. The tests allow for rounding.

### Hints

<details>
<summary>Hint 1: the same in everything else</summary>

Collect the names of all settings that occur in any run. For each run, the list of its values for all names but one is what has to be the same.

</details>

<details>
<summary>Hint 2: lists as keys</summary>

A list cannot be the key of a dictionary. You can keep the groups in a list and look for the one that fits with `==`.

</details>

## Theory

### The best run was also lucky

Each score is partly the setting and partly chance: the seed decides on the first weights and on the order of the data. Whoever picks the best of sixty runs picks good settings and good luck together. When it is repeated, the luck is gone, and the score is lower. This happens nearly always, and people then look for a mistake that does not exist.

### One group, and several

In the example, the larger batch has a slightly better mean with `lr=0.1`: 83 against 82. But its two runs have 80 and 86, and both of the others lie between them. With two seeds, that says nothing. If the ranges do not overlap, and if it is the same in several groups, it begins to say something.

If one group says that the larger batch is better, and another says the opposite, then the two settings depend on each other, and there is no answer to the question which batch is better.

## Explanation

The best run has 91 and appears in none of the comparisons. There is no other run that differs from it in one thing only. It is a hint on where to look next, and nothing more: one would now run it again with one change taken back at a time.

For that to work, everything has to be in the list that can make a difference: all settings, also those that were left at their defaults, the version of the code and of the data, and the seed. It has to be a copy, made at the start. A dictionary that somebody changes afterwards would change the past as well.

Programs such as MLflow or Weights & Biases keep such lists. The question that the function asks is one that you have to ask them.

## Afterwards

<details>
<summary>The best of sixty runs had a larger batch. Why does this not show that a larger batch is better?</summary>

It probably differed in other settings as well, and the best of many was also lucky. One needs runs that are the same in everything but the batch, with several seeds.

</details>

<details>
<summary>What has to be written down for each run, so that it can be compared later?</summary>

All settings, also the defaults, the version of code and data, the seed and the score, as a copy that nobody changes afterwards.

</details>
