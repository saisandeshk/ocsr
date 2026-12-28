---
name: python-names-arguments-defaults
title: The default that remembers
tags: [python, functions, mutation]
difficulty: Intermediate
---

## Statement

This function looks fine and is not:

```python
def collect(item, into=[]):
    into.append(item)
    return into
```

The first call returns `[1]`. The second one, with a 2, returns `[1, 2]`. The empty list is made once, when Python reads the `def`, and not at each call. From then on, all calls without a second argument share it.

Write two functions.

`collect(item, into=None)` does what was meant: it appends the item to the list `into` and returns that list. Without `into`, it starts with a new, empty list each time.

`risky_defaults(function)` finds the mistake in other functions. It returns the names of all parameters whose default is a list, a dict, a set or a `bytearray`, in the order in which they are written.

### Example

```python
print(collect(1), collect(2), collect(3, into=[0]))

def train(data, layers=[], rate=0.1, *, options={}, log=None):
    ...

print(risky_defaults(train))
```

```text output
[1] [2] [0, 3]
['layers', 'options']
```

### Rules

- If the caller passes an empty list as `into`, the item goes into this very list, not into a new one.
- `risky_defaults` also looks at parameters that can only be passed by name, those behind the `*`.
- It does not call the function.

### Hints

<details>
<summary>Hint 1: nothing given, or something empty?</summary>

`if not into:` is true for `None`, and also for `[]`. Which question do you want to ask?

</details>

<details>
<summary>Hint 2: where a function keeps its defaults</summary>

`inspect.signature(function).parameters` is a mapping from names to parameters, in the right order. Each one has a `default`.

</details>

## Theory

### When the default is made

`def` is a statement like any other: it is carried out when the program comes to it, and makes a function object. The defaults are evaluated at this moment and stored in the function, in `function.__defaults__`. At each call, the parameter is tied to the stored object.

For numbers, texts and `None` this makes no difference, since nobody can change them. A list can be changed, and then the stored one is changed.

The moment of the evaluation has a second consequence: `def log(text, time=now())` stamps every message with the time at which the program was started.

### Why None

`None` is the usual sign for "nothing was given". Where `None` itself is a sensible value, one makes an object that nobody else has, `MISSING = object()`, and asks `if value is MISSING`.

## Explanation

`into is None` and not `not into`: an empty list that was passed in belongs to the caller, who expects to find the item in it. With `not into`, it would silently get lost, and only in the case that the list was empty.

`inspect.signature` also works for functions that a decorator has wrapped. `function.__defaults__` alone would miss the parameters behind the `*`, which have their defaults in `__kwdefaults__`.

Tools such as Ruff report this mistake as rule B006. Dataclasses refuse it: `layers: list = []` raises a `ValueError` there, and one has to write `field(default_factory=list)`, a function that makes a new list for each object.

## Afterwards

<details>
<summary>When does Python evaluate the default of a parameter?</summary>

Once, when it carries out the `def`. Every call without that argument gets the same object.

</details>

<details>
<summary>How do you write a parameter that is a new, empty list by default?</summary>

`into=None`, and in the function `if into is None: into = []`.

</details>

<details>
<summary>What is wrong with `if not into: into = []`?</summary>

It also replaces an empty list that the caller passed in, and the caller never sees what was appended.

</details>
