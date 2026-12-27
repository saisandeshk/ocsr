---
name: agentic-validate-tool-arguments
title: Say what was wrong, so that it can be mended
tags: [agents, validation]
difficulty: Intermediate
---

## Statement

A model asks for `book(seats="two", date=…)`. The program must not run this, and "invalid arguments" is a poor answer: the model will try something else at random. If it reads *seats: expected integer, got string*, the next call is right. So a check should find *all* mistakes at once, and say each one in a line that leads to the right call.

Write `check_arguments(args, schema)`. `schema` maps the name of each argument to a dictionary with

- `"type"`: one of `"string"`, `"integer"`, `"number"`, `"boolean"`,
- `"required"`: whether it has to be there. If the key is missing, it is not required.
- optionally `"choices"`, a list of allowed values, and `"min"` and `"max"`, limits that are allowed themselves.

Return the list of all problems, sorted as texts. For the argument `x`, they read:

| Problem | Text |
| --- | --- |
| required, and not there | `x: missing` |
| not in the schema | `x: unknown, expected one of a, b, x` (all names, sorted) |
| wrong type | `x: expected integer, got string` |
| not one of the choices | `x: must be one of 'C', 'F'` (each with `repr`, in the order of the schema) |
| below or above a limit | `x: must be at least 1` or `x: must be at most 8` |

### Example

```python
schema = {
    "city": {"type": "string", "required": True},
    "days": {"type": "integer", "min": 1, "max": 14},
    "unit": {"type": "string", "choices": ["C", "F"]},
}
for line in check_arguments({"days": 30, "unit": "K", "town": "Rome"}, schema):
    print(line)
print(check_arguments({"city": "Rome", "days": True}, schema))
```

```text output
city: missing
days: must be at most 14
town: unknown, expected one of city, days, unit
unit: must be one of 'C', 'F'
['days: expected integer, got boolean']
```

### Rules

- The names of the types that you *got* are `string`, `integer`, `number` (a float), `boolean`, `array` (a list), `object` (a dictionary) and `null`.
- `True` and `False` are no integers and no numbers here, although Python counts them as integers.
- An integer is fine where a number is wanted. A float is no integer, `2.0` neither.
- If the type is wrong, nothing else is said about this argument.

### Hints

<details>
<summary>Hint 1: from a value to the name of its type</summary>

A table from Python's types to these names is enough. `type(value)` is exact: for `True` it is `bool`, while `isinstance(True, int)` is true.

</details>

<details>
<summary>Hint 2: two directions</summary>

One loop goes over the schema and finds what is missing or wrong. The other one goes over the arguments and finds what nobody asked for.

</details>

## Theory

### The reader is a model

An error message for a program has a code. One for a person has a sentence. Here, the reader is a model whose next call depends on this text, so it should hold what is needed for the repair: which argument, what was expected, what came. "Unknown argument" alone leads to guessing. With the list of the right names, the model sees that `town` should have been `city`.

All mistakes at once save turns. Each turn of an agent costs time and money, and a budget of three tries is used up quickly if each reply names only one of three mistakes.

### Why check at all?

What a model writes is input from outside, like a form on a website. It can be wrong by accident, and it can be wrong on purpose, if somebody has hidden instructions in a page that the agent has read. The check stands between the text and the action, and it is a program, so it cannot be talked into anything.

## Explanation

`type(value)` instead of `isinstance` takes care of the trap with `True`. In JSON, `true` and `1` are different things, and a model that answers `true` for a number of days has misunderstood something.

The limits are looked at only if the type is right. Otherwise `"two" < 1` would crash the check itself.

The usual form for this is JSON Schema, with a library that checks it. It knows many more cases, and its messages are written for people. Many agents translate them into lines like the ones above.

## Afterwards

<details>
<summary>What belongs into an error message that a model will read?</summary>

Which argument is wrong, what was expected and what came, and for an unknown name the list of the right ones. And all mistakes together, so that one more try is enough.

</details>

<details>
<summary>Why is isinstance(value, int) the wrong check for an integer argument?</summary>

`True` and `False` count as integers in Python. In JSON, they are something else.

</details>
