---
name: python-errors-exceptions-and-flow
title: Say where it went wrong
tags: [python, errors]
difficulty: Beginner
---

## Statement

A program reads its settings from a file, and one line in it is wrong. `ValueError: could not convert string to float: 'fast'` is true and helps nobody. `line 3: rate = fast is not a number` does. Whoever finds a mistake knows best what it was, and at that place the message has to be made.

Write `parse_settings(text)`. Each line of the text is a setting, `name = number`. Return a dict with the names and the numbers as `float`. Empty lines are passed over, and so is everything from a `#` on.

At the first line that is wrong, raise a `ValueError` whose message begins with `line` and the number of the line, counted from 1. A line can be wrong in three ways: it has no `=`, the part behind it is no number, or the name was there before.

### Example

```python
print(parse_settings("""rate = 0.1   # not too high

epochs = 20"""))
for text in ("rate = 0.1\nepochs = many", "rate 0.1", "rate = 1\n\nrate = 2"):
    try:
        parse_settings(text)
    except ValueError as problem:
        print(problem)
```

```text output
{'rate': 0.1, 'epochs': 20.0}
line 2: epochs = many is not a number
line 1: rate 0.1 has no =
line 3: rate was set before
```

### Rules

- Blanks around the name and the number do not matter.
- Only the beginning of the message is prescribed, `line 2`. Make the rest as helpful as you can.
- The original error of `float` stays visible as the cause of yours.

### Hints

<details>
<summary>Hint 1: numbers for the lines</summary>

`enumerate(text.splitlines(), start=1)` hands out the number along with each line. If you leave out the empty lines before you count, the numbers are wrong.

</details>

<details>
<summary>Hint 2: how much stands in the try?</summary>

Only one call can raise the error that you want to translate. If the `try` holds the whole loop, you also catch errors that you did not think of, and give them a wrong explanation.

</details>

<details>
<summary>Hint 3: one error out of another</summary>

`raise ValueError("…") from problem` makes a new error and keeps the old one as its cause. The user sees both.

</details>

## Theory

### The way of an error

When a line raises an error, Python looks for an `except` that fits. First in the same function. If there is none, the function ends at once, and the search goes on in the one that called it, at the place of the call. So it climbs up until somebody takes it or the program stops. Nothing in between runs any more, except for `finally` and the ends of `with` blocks.

This is why most code needs no `try` at all. Catch an error where you can do something about it: add what you know, try something else, or tell the user. In all other places, let it pass.

### Loud is better than silent

The tempting alternative is to skip a bad line, or to take 0 for it. The program then runs for three hours with a learning rate of 0. An error at the start costs a minute.

## Explanation

`line.partition("=")` returns three parts, and the middle one is empty if there is no `=`. This saves a special case for lines with none or with several.

`except ValueError as problem` catches only what `float` raises. A bare `except:` would catch everything, including a typing mistake in your own code and the Ctrl+C of the user.

Without `from problem`, Python shows the old error as well, with the words "during handling of the above exception, another exception occurred". That sounds like a second accident. With `from`, it says that the one was the cause of the other.

## Afterwards

<details>
<summary>What happens to an error that nobody in the function catches?</summary>

The function ends at once, and the error goes on to the one that called it, at the place of the call, until somebody catches it.

</details>

<details>
<summary>Where should you catch an error?</summary>

Where you can do something about it: explain it better, try something else, or tell the user. In all other places it should pass.

</details>

<details>
<summary>What does `raise NewError(...) from old` say?</summary>

That the old error was the cause of the new one. Both are shown.

</details>
