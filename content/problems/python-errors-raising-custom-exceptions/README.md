---
name: python-errors-raising-custom-exceptions
title: An error for wrong shapes
tags: [python, errors, arrays]
difficulty: Beginner
---

## Statement

Most mistakes in a neural network are wrong shapes. Often they do not show where they happen but ten lines later, or not at all, because NumPy stretches the array until it fits. A line at the beginning of a function that says which shape it expects finds them at once.

Write an error of your own and a function that raises it.

`ShapeError` is a kind of `ValueError`. It is made with `ShapeError(name, expected, got)`, keeps the three as attributes of the same names, and its text names all three.

`check_shape(array, expected, name="array")` compares the shape of the array with `expected`, a tuple in which each entry says something about one axis:

- a number: the axis has exactly this length,
- `None`: any length is fine,
- a text such as `"batch"`: any length is fine, but wherever the same text stands, the length has to be the same.

If all is well, it returns a dict with the length for each of these texts. If not, it raises a `ShapeError`.

### Example

```python
images = np.zeros((8, 3, 32, 32))
print(check_shape(images, ("batch", 3, "side", "side")))
print(check_shape(images, (None, 3, None, None)))
try:
    check_shape(np.zeros((8, 32, 30)), ("batch", "side", "side"), name="mask")
except ShapeError as problem:
    print(problem.name, problem.expected, problem.got)
```

```text output
{'batch': 8, 'side': 32}
{}
mask ('batch', 'side', 'side') (8, 32, 30)
```

### Rules

- The number of axes has to be right too.
- Whoever catches a `ValueError` also catches a `ShapeError`.
- `str(problem)` holds the name and both shapes, as they are printed as tuples.

### Hints

<details>
<summary>Hint 1: a class of its own</summary>

`class ShapeError(ValueError):` with an `__init__` that stores the three things. What do you hand to `super().__init__`, so that `str(problem)` gives a readable text?

</details>

<details>
<summary>Hint 2: names that come up twice</summary>

Keep a dict of the texts seen so far. `sizes.setdefault(name, length)` stores the length if the name is new and returns what is stored. When does the result differ from the length?

</details>

## Theory

### Why an error of one's own

A caller can only react to an error that it recognizes. `except ShapeError` catches this one and nothing else. The alternative is to look into the text of the message, which breaks as soon as somebody writes it better.

The attributes are for programs, the text is for people. A program that wants to know which axis was wrong reads `problem.got`, and never cuts numbers out of a sentence.

### Where it belongs in the family

Errors are classes, and `except` catches a class with all of its descendants. `ShapeError` under `ValueError` means that old code, which catches `ValueError`, goes on working. A library often has one error of its own at the top, and all others below it, so that users can catch everything from this library with a single line.

Choose the parent by its meaning: `ValueError` for a wrong value of the right kind, `TypeError` for the wrong kind, `KeyError` and `IndexError` for something that is not there.

## Explanation

`super().__init__(message)` is what gives the error its text. Without it, `str(problem)` shows the raw arguments.

The function returns the lengths that it found. So one line can check and read at once: `n = check_shape(x, ("batch", 784))["batch"]`.

A check like this costs less than a microsecond and saves hours. People also write the shapes into the types, with the package `jaxtyping`: `x: Float[Array, "batch 784"]`. It is the same idea in the place where a reader looks first.

## Afterwards

<details>
<summary>Why does one write a class for an error, in place of a `ValueError` with a good text?</summary>

So that callers can catch exactly this error, and read its details from attributes. A text is for people, and nobody should have to search in it.

</details>

<details>
<summary>What does `except ValueError` catch?</summary>

`ValueError` and all classes that descend from it, such as a `ShapeError(ValueError)`.

</details>
