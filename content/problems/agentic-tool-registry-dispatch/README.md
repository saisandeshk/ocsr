---
name: agentic-tool-registry-dispatch
title: An error is an answer
tags: [agents, python]
difficulty: Intermediate
---

## Statement

The tools of an agent are plain Python functions. Two things are needed around them. The model has to be told which tools there are and what they take, and nobody wants to write that by hand and keep it up to date: Python knows it already. And if a call fails, the agent must not crash. The model asked for something, and "that did not work, because …" is an answer that it can use.

Write a class `Toolbox`:

- `add(fn)` takes a function under its own name, and returns the function, so that it can be used as a decorator. A name that is taken is a `ValueError`.
- `describe()` returns one line for each tool, sorted by name, such as `area(width: float, height: float = 1.0): The area of a rectangle.` It consists of the name, the signature as Python writes it, without the type of the result, a colon, a space, and the first line of the docstring.
- `call(name, arguments)` runs a tool with these arguments (a dictionary) and never raises an `Exception`. The answer is `{"ok": True, "result": …}` or `{"ok": False, "error": …}` with one of these texts:

| What happened | Error |
| --- | --- |
| there is no such tool | `no tool 'x', only a, b` (the names, sorted) |
| the arguments do not fit | `wrong arguments: ` and the message of Python's `TypeError` |
| the tool raised an exception | the name of its class, a colon, a space, and its message |

### Example

```python
box = Toolbox()

@box.add
def area(width: float, height: float = 1.0) -> float:
    """The area of a rectangle.

    Both sides in meters."""
    return width * height

print(box.describe())
print(box.call("area", {"width": 3, "height": 2}))
print(box.call("area", {"with": 3})["error"])
print(box.call("area", {"width": None})["error"])
```

```text output
['area(width: float, height: float = 1.0): The area of a rectangle.']
{'ok': True, 'result': 6}
wrong arguments: missing a required argument: 'width'
TypeError: unsupported operand type(s) for *: 'NoneType' and 'float'
```

### Rules

- The last two calls of the example both end in a `TypeError`. The first one is about the call, and the tool has not run. The second one comes from *inside* the tool. Tell them apart.
- Every tool has a docstring. Its first line has no blanks around it in the result.
- What the tool returns is passed on as it is, `None` too.

### Hints

<details>
<summary>Hint 1: Python describes its functions</summary>

`inspect.signature(fn)` gives an object that prints as `(width: float, height: float = 1.0) -> float`. Its method `replace(return_annotation=…)` can take the last part away. `inspect.Signature.empty` stands for "nothing there".

</details>

<details>
<summary>Hint 2: do the arguments fit?</summary>

`signature.bind(**arguments)` puts the arguments in their places without running the function. If they do not fit, it raises a `TypeError`. So this error can be caught before the tool runs.

</details>

## Theory

### Who should see which error?

A program has two kinds of errors. A mistake in the *program* should stop it loudly, so that somebody repairs it. A failure in the *world* (the file is not there, the server is busy, the date does not exist) belongs to the normal course of things.

For an agent, everything that happens inside a tool is of the second kind. The model has made a proposal, and the result of the proposal is an error message. A person who gets "no such file: reports.csv" looks into the folder next, and a model does the same. If the exception ended the program, it would never get the chance.

### One source for the description

The line that the model reads is made from the function itself. If somebody adds an argument, the description changes with it. A description that was written by hand is right on the first day.

## Explanation

`bind` before the call is the key. Whoever wraps `fn(**arguments)` in a single `try` with `except TypeError` tells the model "wrong arguments" for a mistake that lies deep in the tool, and the model will change arguments that were right.

`except Exception` does not catch `KeyboardInterrupt`, so the agent can still be stopped.

An error text should be short. A page of traceback fills the context and helps nobody. Write the traceback into the log, and give the model the last line.

What is missing here for real use: a limit for the time of a call, and a limit for the length of a result.

## Afterwards

<details>
<summary>A tool of an agent raises an exception. What should happen?</summary>

The agent goes on. The model gets the error as the result of its call, in one line, and can try something else. The full traceback goes into the log.

</details>

<details>
<summary>How do you tell a call with wrong arguments from a TypeError inside the function?</summary>

`inspect.signature(fn).bind(**arguments)` checks the arguments without running the function. Everything that fails after that comes from inside.

</details>
