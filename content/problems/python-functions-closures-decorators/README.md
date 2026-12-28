---
name: python-functions-closures-decorators
title: A function that remembers its answers
tags: [python, decorators, closures]
difficulty: Intermediate
---

## Statement

Some functions take long and are asked the same thing again and again. If the answer depends on the arguments only, it is enough to compute it once and to remember it. You can add this to any function without changing it: with a *decorator*, a function that takes a function and returns a new one that stands in its place.

Write `remember(function)`. The new function takes the same arguments as the old one. If it has seen them before, it returns the stored answer. If not, it calls the old function, stores the answer and returns it.

Two more things belong to a good decorator. The new function keeps the name and the description of the old one, and it lets one look inside: `new.answers` is the dict in which it stores.

### Example

Computed the simple way, `fib(80)` would take longer than you will live. With a memory, each number is computed once.

```python
@remember
def fib(n):
    """The n-th Fibonacci number."""
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(80), len(fib.answers), fib.__name__)
```

```text output
23416728348467685 81 fib
```

### Rules

- Arguments may come by name. `f(a=1, b=2)` and `f(b=2, a=1)` are the same call. `f(1, 2)` may count as another one.
- An answer of `None` is an answer and is stored too.
- If the old function raises an error, nothing is stored, and the error comes out.
- Two functions with this decorator do not share their answers.

### Hints

<details>
<summary>Hint 1: three layers</summary>

`remember` makes an empty dict and defines an inner function that uses it. Then it returns the inner function. Where must the dict be made, so that each decorated function has one of its own?

</details>

<details>
<summary>Hint 2: arguments as a key</summary>

`args` is a tuple and can be a key. `kwargs` is a dict and cannot. What can you make of a dict that does not depend on the order?

</details>

<details>
<summary>Hint 3: name and description</summary>

`functools.wraps(function)` is itself a decorator, for the inner function. It copies the name, the description and more from the old one.

</details>

## Theory

### What the @ does

```python
@remember
def fib(n): ...
```

is short for `fib = remember(fib)` after the definition. From then on, the name `fib` leads to the new function. So the calls *inside* of `fib` also go through the memory, and this is what saves the time: the name is looked up at each call.

### Where the dict lives

The dict is made when the function is decorated. The inner function uses it, so it stays alive as long as that function does. Nobody else can reach it, unless you attach it, as here with `new.answers = answers`.

## Explanation

The key is `(args, tuple(sorted(kwargs.items())))`. Both parts are tuples, and sorting takes the order out.

`if key not in answers` asks whether there is an answer. `answers.get(key) is None` would compute a function that returns `None` again each time.

A decorator without `functools.wraps` works, and later costs somebody an hour: in every error message and in `help`, the function is called `wrapper`.

Not every function may be remembered. If the answer depends on the time, on a file or on chance, the old answer is wrong. If it is a list, all callers get the same one, and a change by one of them reaches the others. And the memory never forgets, so in a program that runs for weeks it needs a limit. `functools.lru_cache(maxsize=…)` in the standard library has one.

## Afterwards

<details>
<summary>What does `@remember` in the line above `def f` mean?</summary>

After the definition, `f = remember(f)` is carried out. The name `f` then leads to what the decorator returned.

</details>

<details>
<summary>Why does a decorator use `functools.wraps`?</summary>

So that the new function keeps the name, the description and the signature of the old one. Otherwise every decorated function is called the same in error messages.

</details>

<details>
<summary>For which functions is a memory of the answers wrong?</summary>

For those whose answer depends on more than the arguments, such as the time, a file or chance, and for those that are called because of what they do.

</details>
