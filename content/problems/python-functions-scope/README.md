---
name: python-functions-scope
title: Which x is meant?
tags: [python, functions, scope]
difficulty: Intermediate
---

## Statement

A program can have many things called `x`. When Python reads a name inside a function, it looks in four places, one after the other: among the names of the function itself (*local*), of the function around it (*enclosing*), of the module (*global*), and at last among the names that are always there, such as `len` (*builtins*). The first one that has the name wins.

There is one rule on top, and it surprises everybody once. If a function assigns to a name *anywhere* in its body, the name is local in the *whole* body, before the assignment too:

```python
x = 10
def f():
    print(x)      # UnboundLocalError
    x = 5
```

Write the function that Python has built in for this: `resolve(name, scopes, assigned=())`.

- `scopes` is a list of dicts from the inside to the outside. `scopes[0]` holds the local names that have a value at this moment.
- `assigned` holds all names that the function assigns to anywhere in its body.

Return the object that the name leads to. If no place has it, raise a `NameError`. If the name is in `assigned` but has no value yet, raise an `UnboundLocalError`, whatever the outer places hold.

### Example

```python
module = {"x": 10, "rate": 0.1}
always = {"len": len, "print": print}
print(resolve("x", [{"x": 5}, module, always]))
print(resolve("rate", [{"x": 5}, module, always]))
print(resolve("len", [{"x": 5}, module, always]) is len)
try:
    resolve("x", [{}, module, always], assigned={"x"})
except UnboundLocalError as problem:
    print(type(problem).__name__)
```

```text output
5
0.1
True
UnboundLocalError
```

### Rules

- A name can be tied to `None`, 0 or an empty list. It exists all the same, and the search ends there.
- Outside of any function there is only the module and the builtins. So the number of dicts varies.
- No dict is changed.

### Hints

<details>
<summary>Hint 1: there or not there</summary>

`scope.get(name)` returns `None` if the name is missing, and also if it is tied to `None`. Which question tells the two apart?

</details>

<details>
<summary>Hint 2: the rule on top</summary>

When does the search have to stop before it has begun? You need to look at `assigned` and at the first dict only.

</details>

## Theory

### Why assignment decides

Python reads the whole function before it runs it, and settles for each name where it lives. A name that is assigned to gets a place among the local ones. Reading it before it has a value finds the place empty. That is an `UnboundLocalError`, a special kind of `NameError`.

This also holds for `x += 1`, which reads and assigns. A counter outside of the function cannot be changed this way. `global x` or `nonlocal x` say that the name is one of the module or of the function around. Mostly it is better to pass the value in and to return the new one.

### What makes a scope, and what does not

Functions make one, and so do lambdas and comprehensions: the `i` in `[i for i in range(3)]` does not exist outside. An `if`, a `for` or a `with` does not. After a loop, its variable is still there, with the last value.

A class body has names of its own, and the functions in it do not see them: this is why methods have to write `self.rate` and not `rate`.

## Explanation

`if name in scope` asks whether the name exists. `scope.get(name) or …` would pass over 0 and empty lists and go on to an outer name, which is wrong and hard to find.

`UnboundLocalError` belongs under `NameError`, so whoever catches a `NameError` catches both.

The search from the inside to the outside is called *LEGB*, after its four places. It also explains why a variable called `list` or `sum` is a bad idea: from then on, the name of the builtin is hidden in the whole module, and `list(x)` fails with a message that seems to make no sense.

## Afterwards

<details>
<summary>In which order does Python look for a name?</summary>

In the function itself, in the functions around it, in the module, and among the builtins.

</details>

<details>
<summary>A module has `n = 0`. Inside a function, `n += 1` fails. Why?</summary>

The assignment makes `n` a local name of the function. Reading it for the `+` finds no value yet: `UnboundLocalError`.

</details>

<details>
<summary>What happens if you call a variable `sum`?</summary>

It hides the builtin function of that name, from there on and in the whole scope. `sum(values)` then tries to call your variable.

</details>
