---
name: agentic-argument-coercion
title: Read what was meant, but never guess (argument types)
tags: [agents, tools]
difficulty: Intermediate
---

## Statement

A model calls a tool with `{"limit": "5"}`, and the tool wants a number. To refuse that costs a whole round, and everybody knows what was meant. So one reads the text as the number 5. But where does it end? `"5 items"`, `"1,000"`, `"yes"`, `"about 5"`: each of them can be read in some way, and one day the tool deletes a thousand files where one was meant. A good rule: a value is changed only if nothing gets lost and there is only one way to read it.

`schema` says for each argument which type it should have. Write `coerce(args, schema)`. It returns the pair of a new dictionary and a list of notes, one for each value that was changed.

| type | is taken as it is | is changed |
| --- | --- | --- |
| `"integer"` | an `int` | a `float` without a fraction, or a text that is a number without one: `5.0`, `"5"`, `" -5 "`, `"5.0"` |
| `"number"` | an `int` or a `float` | a text that is a number: `"2.5"`, `"5"` becomes `5` |
| `"boolean"` | `True`, `False` | the texts `true` and `false`, in capitals or not |
| `"string"` | a text | an `int`: `5` becomes `"5"` |
| `"list"` | a list | any other value `x` becomes `[x]` |

Everything else is a `ValueError` with the text `"limit: 5 items is no integer"`: the name, the value as `str` gives it, and the type. A note has the form `"limit: '5' became 5"`, with `repr` for both values.

### Example

```python
schema = {"limit": "integer", "price": "number", "all": "boolean",
          "name": "string", "tags": "list"}
args = {"limit": "5", "price": 3, "all": "False", "name": 12, "tags": "new"}
fixed, notes = coerce(args, schema)
print(fixed)
print(*notes, sep="\n")
for value in ("5 items", "1,000", 5.5, True):
    try:
        print(coerce({"limit": value}, schema))
    except ValueError as e:
        print(e)
```

```text output
{'limit': 5, 'price': 3, 'all': False, 'name': '12', 'tags': ['new']}
limit: '5' became 5
all: 'False' became False
name: 12 became '12'
tags: 'new' became ['new']
limit: 5 items is no integer
limit: 1,000 is no integer
limit: 5.5 is no integer
limit: True is no integer
```

### Rules

- A text is a number if it has an optional sign, digits, and at most one point with digits on both sides: `"-2.50"`, but not `"1e5"`, `".5"`, `"1,000"` or `"nan"`. Spaces around it do not matter.
- `True` is an `int` for Python. Here it is no number.
- Arguments that are not in the schema stay as they are. `args` is not changed.
- The arguments are looked at in their order, and the first one that cannot be read raises the error.

### Hints

<details>
<summary>Hint 1: one pattern for numbers</summary>

`re.fullmatch(r"[+-]?\d+(\.\d+)?", text.strip())` says whether a text is a number, and its first group whether it has a point.

</details>

<details>
<summary>Hint 2: True again</summary>

`type(x) is int` is false for `True`, while `isinstance(x, int)` is true.

</details>

## Theory

### Where helping becomes guessing

`"5"` has one meaning. `"1,000"` is a thousand in London and one in Berlin. `"yes"` seems clear, but then `"y"`, `"on"` and `"1"` want to be read too, and `"no"` is a country in a list of countries. The border is where a second person could read it differently.

`5.0` can become 5, since nothing is lost. `5.5` cannot: whoever rounds decides something that the caller did not say.

### Say what was done

The notes go back to the model together with the result. It learns what it should have sent, and a person who reads the log can see why the tool was called with another value. Changes that nobody is told about are the hardest mistakes to find.

## Explanation

The function changes types and never contents. Whether 5 is a sensible limit is the question of [another check](agentic-validate-tool-arguments).

The most famous case of guessing is JavaScript, where `"5" + 1` is `"51"` and `"5" - 1` is 4. YAML once read `no` as false, and lists of countries lost Norway. In both cases somebody wanted to help.

In Python, Pydantic does this work. In its usual mode it is about as generous as this function, except that it also takes `"yes"` and `"on"` for true. In its strict mode it changes nothing at all.

## Afterwards

<details>
<summary>When may a program read "5" as the number 5, and when should it refuse?</summary>

If nothing is lost and there is only one way to read it. "1,000" or "5 items" can be read in more than one way, and are refused.

</details>

<details>
<summary>What should a program do besides changing a value?</summary>

Say so. The caller learns what it should have sent, and the log explains why another value was used.

</details>
