---
name: python-truthy-falsy
title: 0 is not nothing (truthy and falsy)
tags: [python, basics]
difficulty: Beginner
---

## Statement

A program takes its settings from several places: first what was typed on the command line, then a file, then the defaults. The first place that says something wins. `given or default` looks as if it did this. It does something else. `or` goes on to the next value for everything that counts as false: `None`, but also `0`, `""`, `[]` and `False`. Whoever turns the dropout off with a 0 trains with 0.1, and nothing tells them.

Write two functions in which only `None` means "not said".

- `first_given(*values)` returns the first of the values that is not `None`. If there is none, it returns `None`.
- `settings(*places)` takes any number of dictionaries, the strongest first. It returns a new dictionary with every key that stands in at least one of them, and for each key the first value that is not `None`.

### Example

The reader has set two things: no dropout, and an empty name. The first line shows what `or` makes of it.

```python
typed = {"dropout": 0, "name": "", "epochs": None}
defaults = {"dropout": 0.1, "name": "test", "epochs": 10, "layers": [64, 64]}
print({key: typed.get(key) or defaults[key] for key in defaults})
print(settings(typed, defaults))
print(first_given(None, 0, 5), first_given(None, None))
```

```text output
{'dropout': 0.1, 'name': 'test', 'epochs': 10, 'layers': [64, 64]}
{'dropout': 0, 'name': '', 'epochs': 10, 'layers': [64, 64]}
0 None
```

### Rules

- The values can be anything, also lists and NumPy arrays. The value itself is returned, not a copy of it.
- If a key has only the value `None`, wherever it stands, it is in the result with `None`.
- The order of the keys in the result does not matter. Without any dictionary, the result is an empty one.
- The dictionaries that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: what exactly is asked?</summary>

`if value` asks "does this count as true?". `if value is not None` asks "is there a value?". Which of the two is the question here?

</details>

<details>
<summary>Hint 2: from one function to the other</summary>

For a single key, collect what each place says about it. A dictionary says `None` for a key that it does not have, if you ask with `.get`. Then the first function has the answer.

</details>

## Theory

### What counts as false

| kind | counts as false | counts as true |
| --- | --- | --- |
| nothing | `None` | |
| numbers | `0`, `0.0`, `False` | everything else, also `-1` and `nan` |
| collections and texts | the empty ones: `""`, `[]`, `{}`, `set()` | everything with a length above 0, also `"0"`, `" "` and `[0]` |

Python asks an object for its `__bool__`, and if it has none, for its `__len__`. An object with neither is always true.

An array with several elements refuses: is `[0, 1]` true? NumPy raises a `ValueError`, because the answer could be "any of them" or "all of them".

## Explanation

`a or b` does not return `True` or `False`. It returns `a` if `a` counts as true, and `b` otherwise. That is why it is used for defaults, and why it is wrong as soon as a value like 0 has a meaning of its own.

The same mistake has a quieter form: `if rate:` where `if rate is not None:` was meant. Look for it wherever a function has a parameter with the default `None` that may also be a number.

`typed.get("epochs", 10)` does not help here either. The second argument is used only if the *key* is missing. In the example the key is there, with the value `None`.

Use `is not None` and not `!= None`. Two objects decide themselves what `!=` means, and an array compares each of its elements. `is` asks whether it is the one object `None`, and always has a plain answer.

If `None` itself is a value that somebody may choose, take another object for "not said": `MISSING = object()`, and ask `value is not MISSING`.

## Afterwards

<details>
<summary>What is wrong with <code>rate = rate or 0.1</code>?</summary>

A rate of 0 counts as false, so it is replaced as well. `0.1 if rate is None else rate` replaces only what was not given.

</details>

<details>
<summary>What do <code>0 or 5</code> and <code>3 or 5</code> return?</summary>

5 and 3. `or` returns one of its two values, not `True` or `False`: the first if it counts as true, otherwise the second.

</details>

<details>
<summary>Which of these count as true: <code>"0"</code>, <code>[0]</code>, <code>0.0</code>, <code>" "</code>?</summary>

All but `0.0`. For texts and collections only the length counts, not what is in them.

</details>
