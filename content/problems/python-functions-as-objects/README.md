---
name: python-functions-as-objects
title: A function made of functions
tags: [python, functions]
difficulty: Beginner
---

## Statement

A function in Python is an object like a list or a number. You can give it another name, put it into a list, pass it on, and make new ones while the program runs. This is what a neural network does with its layers, and what a program does that prepares data in several steps.

Write `pipeline(*steps)`. `steps` are functions. It returns a *new function* that passes its input through all of them, from the first to the last: the result of each step is the input of the next one.

```text
prepare = pipeline(a, b, c)

prepare(x)   is   c(b(a(x)))
```

The first step may take several arguments, also by name. All others get exactly one, the result of the step before.

### Example

```python
clean = pipeline(str.strip, str.lower, lambda text: text.split(" "), len)
print(clean("  How many words are there "))
print(pipeline(max, float)(3, 7, 5))
print(pipeline(sorted, list.copy)([2, 3, 1], reverse=True))
```

```text output
5
7.0
[3, 2, 1]
```

### Rules

- `pipeline` itself calls none of the steps. They run when the new function is called, each one once.
- Without any step, the new function returns the one argument it gets, as it is.
- The new function can be called as often as one likes, and it can be a step in another pipeline.

### Hints

<details>
<summary>Hint 1: a function that returns a function</summary>

Inside of `pipeline`, write `def run(…):` and return `run` at the end, without parentheses. The inner function may use `steps`, although `pipeline` has ended long ago when it runs.

</details>

<details>
<summary>Hint 2: the first one is different</summary>

`def run(*args, **kwargs)` takes any arguments, and `first(*args, **kwargs)` passes them on. How do you get the first step and the rest from `steps`?

</details>

<details>
<summary>Hint 3: no step at all</summary>

What do you have to do so that `first, *rest = steps` works if there is nothing? One way is a first step that does nothing.

</details>

## Theory

### With and without parentheses

`len` is the function. `len(x)` is what it returns. The whole difference between passing a function on and running it lies in the parentheses, and forgetting this is the most frequent mistake here: `pipeline(strip(), lower())` calls both at once, before there is a pipeline.

### What the inner function remembers

When `pipeline` returns, its names would normally disappear. But `run` still uses `steps`, so Python keeps this name alive for it, tied to `run` itself. A function with such a memory is called a *closure*. Each call of `pipeline` makes a new `run` with a `steps` of its own.

## Explanation

`steps` arrives as a tuple, because of the star. A tuple cannot be changed, so nobody can add a step to a finished pipeline by accident. With a list that was passed in, this would be possible, and it would happen at some point.

An empty pipeline that returns its input may look like a special case that nobody needs. It is the opposite: it lets you build a pipeline from a list of steps that depends on settings, without asking each time whether the list is empty. Mathematics has the same rule: an empty product is 1.

`torch.nn.Sequential` is this function in the form of a class, because its steps have parameters that an optimizer must find.

## Afterwards

<details>
<summary>What is the difference between `f` and `f()` when you pass it to another function?</summary>

`f` passes the function itself on, to be called later. `f()` calls it now and passes on what it returns.

</details>

<details>
<summary>How can an inner function use the names of the outer one after that has ended?</summary>

Python keeps the names that the inner function uses alive, together with it. Such a function is a closure.

</details>
