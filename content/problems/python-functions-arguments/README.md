---
name: python-functions-arguments
title: How arguments find their parameters
tags: [python, functions]
difficulty: Intermediate
---

## Statement

`train(data, 0.1, epochs=5)`: three things are handed over, and the function has names for four. Which goes where? Python settles this before the function runs, by rules that are always the same. You write them down.

`bind(parameters, defaults, args, kwargs)` returns a dict that says for each parameter which value it gets.

- `parameters` is a list of names, in the order in which the function has them.
- `defaults` is a dict with the default of each parameter that has one.
- `args` is a tuple of what was handed over by position, `kwargs` a dict of what was handed over by name.

The rules: what comes by position fills the parameters from the left. What comes by name goes to the parameter of that name. What is still empty takes its default.

Three things can go wrong, and each raises a `TypeError`: a parameter gets two values, something is handed over that no parameter takes, or a parameter stays empty.

### Example

```python
names, defaults = ["data", "rate", "epochs", "seed"], {"epochs": 1, "seed": None}
print(bind(names, defaults, ([1, 2], 0.1), {"epochs": 5}))
calls = [(([1], 0.1), {"rate": 0.2}), (([1],), {}), (([1], 0.1), {"speed": 3})]
for args, kwargs in calls:
    try:
        bind(names, defaults, args, kwargs)
    except TypeError as problem:
        print("TypeError")
```

```text output
{'data': [1, 2], 'rate': 0.1, 'epochs': 5, 'seed': None}
TypeError
TypeError
TypeError
```

### Rules

- The dict has all parameters, in the order of `parameters`.
- `None` is a value like any other: who hands over `None` for a parameter with a default gets `None`.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: from the left</summary>

`zip(parameters, args)` pairs the first names with the values that came by position. What does `zip` do if there are more values than names? You have to notice that yourself.

</details>

<details>
<summary>Hint 2: by name</summary>

For each name in `kwargs`, two questions: is there such a parameter at all, and does it have a value already?

</details>

<details>
<summary>Hint 3: what is still empty</summary>

At the end, go through all parameters in order. Each has a value, or a default, or neither.

</details>

## Theory

### Why these rules

Positions are short and names are clear. A call may mix them, but the positions come first: after `f(x=1, 2)` it would be hard to say what the 2 belongs to, and Python refuses it as a syntax error.

The rules also explain why adding a parameter in the middle of a function is dangerous. All callers that use positions now hand their values to the wrong names, without any message. New parameters go to the end, with a default.

### The star and the slash

A function can restrict how its parameters are filled. Behind a `*`, they can only be handed over by name: `def train(data, *, rate)` makes sure that nobody writes `train(data, 0.1)` and leaves the reader to guess what 0.1 is. Before a `/`, they go only by position.

In a call, `f(*values)` hands over the items of a list by position, and `f(**options)` those of a dict by name. In a definition, `*args` and `**kwargs` collect what is left over.

## Explanation

The order of the checks decides which message comes, and all of them are a `TypeError`. A good message names the parameter: "rate got two values" helps more than "bad call".

`{name: … for name in parameters}` at the end puts everything into the right order, whatever the order was in which the values came in.

A default is looked up with `name in defaults`, since a default can be `None`. `defaults.get(name)` would turn a missing required argument into `None`, and the mistake would show up somewhere deep in the function.

`inspect.signature(f).bind(*args, **kwargs)` does all of this for real functions. Decorators use it, for instance to notice that `f(1, b=2)` and `f(a=1, b=2)` are the same call.

## Afterwards

<details>
<summary>In which order does Python fill the parameters of a function?</summary>

First by position from the left, then by name, and what is still empty takes its default.

</details>

<details>
<summary>What does the `*` do in `def train(data, *, rate=0.1)`?</summary>

`rate` can only be handed over by name. `train(data, 0.1)` is an error.

</details>

<details>
<summary>Why is it dangerous to insert a parameter in the middle of a function that others use?</summary>

Calls that hand over by position now fill the wrong parameters, and often without an error.

</details>
