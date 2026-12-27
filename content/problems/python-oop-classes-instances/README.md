---
name: python-oop-classes-instances
title: One class, many objects
tags: [python, classes]
difficulty: Beginner
---

## Statement

During training you want to keep numbers: the loss at each step, the accuracy at each epoch. And you want to ask questions about them later. A class puts the numbers and the questions together.

Write the class `History`. `History()` makes an empty one. Each object has these methods:

- `log(name, value)` adds a value to the series of this name.
- `last(name)` returns the value that was added last.
- `best(name, mode="min")` returns the pair `(step, value)` of the best value, with steps counted from 0. For `"min"` the smallest is best, for `"max"` the largest. Of several equally good ones, it is the first.
- `names()` returns the names in the order in which they first came up.

There is a trap in this task that many people have walked into: two histories must know nothing about each other.

### Example

```python
training, testing = History(), History()
for loss in (0.9, 0.4, 0.6):
    training.log("loss", loss)
testing.log("accuracy", 0.7)
print(training.best("loss"), training.last("loss"), training.names())
print(testing.names(), testing.best("accuracy", mode="max"))
```

```text output
(1, 0.4) 0.6 ['loss']
['accuracy'] (0, 0.7)
```

### Rules

- Asking about a name without values raises a `KeyError`. Asking does not create the name.
- Any other `mode` raises a `ValueError`.
- What `names()` returns belongs to the caller. A change in it does not change the history.

### Hints

<details>
<summary>Hint 1: where does the dict live?</summary>

You need a dict from names to lists of values. If it stands in the class body, there is one for all objects. Where must it be made, so that each object gets one of its own?

</details>

<details>
<summary>Hint 2: a list for each name</summary>

`setdefault(name, [])` returns the list for the name and makes an empty one if there is none. A `defaultdict` does this as well, but also when somebody only asks.

</details>

<details>
<summary>Hint 3: the best and its step</summary>

`enumerate(values)` gives pairs of step and value. `min` and `max` take a `key` that says by what they compare. Which of several equal ones do they return?

</details>

## Theory

### The class and its objects

A class is an object too, with a dict of its own. In it stand the methods and everything that is assigned in the class body. An instance has a second dict, with what is assigned to `self`.

`history.values` is looked up in the instance first and then in the class. So this works, and is wrong:

```python
class History:
    values = {}                       # one dict, for all

    def log(self, name, value):
        self.values.setdefault(name, []).append(value)
```

`self.values` finds nothing in the instance and takes the dict of the class. Every history writes into the same one. With `self.values = {}` in `__init__`, each instance has its own.

### What __init__ is for

`History()` makes an empty object and then calls `__init__` on it, to fill it. Everything that an object needs should be there when `__init__` is done. An attribute that only comes into being in some method later is a source of errors that depend on the order of the calls.

## Explanation

Numbers and texts in the class body do no harm, since nobody can change them: `self.step += 1` reads the one from the class and writes one to the instance. This makes the mistake with a dict so surprising. It is the same trap as with [default values](python-names-arguments-defaults).

`min(enumerate(values), key=lambda pair: pair[1])` compares by the value and returns the first of several equal ones. Without the key, it would compare the steps.

`sys.modules`, a logger or the settings of a program are things that exist once on purpose. If something is meant to be shared by all objects, write it as `History.values`, so that the reader sees it is no mistake.

## Afterwards

<details>
<summary>A class has `items = []` in its body. What do its objects share?</summary>

The list. `self.items.append(x)` in one of them can be seen in all. It belongs into `__init__`, as `self.items = []`.

</details>

<details>
<summary>Where does Python look for `obj.name`?</summary>

First in the object itself, then in its class, and then in the classes above that one.

</details>
