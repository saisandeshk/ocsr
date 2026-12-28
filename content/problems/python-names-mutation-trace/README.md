---
name: python-names-mutation-trace
title: Python's memory in twenty lines
tags: [python, objects, names, interpreters]
difficulty: Intermediate
---

## Statement

If you can say what a program leaves behind, you have understood how names and objects work. Here you write the machine that says it. It knows four kinds of steps, each a tuple:

| step | what it means in Python |
| --- | --- |
| `("new", "a", [1, 2])` | `a = [1, 2]` |
| `("bind", "b", "a")` | `b = a` |
| `("copy", "c", "a")` | `c = list(a)` |
| `("append", "b", 3)` | `b.append(3)` |

Write `run(steps)`. It carries out the steps in order and returns two things:

- a dict that says for each name which numbers its list holds at the end, with the names in the order in which they first appeared,
- a list of the groups of names that share one list, each group sorted, and the groups sorted by their first name. A name that has its list to itself is in no group.

### Example

`b` is `a`, so the 3 is in both. `c` was copied before. Then `a` moves on to a new list, and `b` keeps the old one.

```python
state, shared = run([
    ("new", "a", [1, 2]),
    ("bind", "b", "a"),
    ("copy", "c", "a"),
    ("append", "b", 3),
    ("bind", "d", "b"),
    ("new", "a", [9]),
])
print(state)
print(shared)
```

```text output
{'a': [9], 'b': [1, 2, 3], 'c': [1, 2], 'd': [1, 2, 3]}
[['b', 'd']]
```

### Rules

- The lists in `steps` belong to the caller. Running the same steps twice gives the same result, and changes nothing in them.
- A step that uses a name before it has a list raises a `NameError`. An unknown kind of step raises a `ValueError`.

### Hints

<details>
<summary>Hint 1: let Python do the work</summary>

A dict from names to lists is already a model of what Python does. What does `names["b"] = names["a"]` do to the list?

</details>

<details>
<summary>Hint 2: whose list is it?</summary>

If you put the list from the step into your dict as it is, `append` changes the list of the caller. What should `new` do?

</details>

<details>
<summary>Hint 3: a dict that complains in its own way</summary>

A missing key raises a `KeyError`. You need a `NameError`. Either look before you take it, or turn the one into the other with `raise … from None`.

</details>

## Theory

### Two maps, not one

One could think that a program is a map from names to values. Then `b = a` would write the value of `a` into `b`, and a later `append` to one of them would leave the other alone. This picture is right for numbers and texts, which cannot change, and wrong for everything else.

The right picture has two steps: names lead to objects, and objects have content. Assignment changes the first map, methods such as `append` the second. That is all. Every surprise with lists that change "by themselves" comes from drawing one arrow where there are two.

### Real Python

In a real module, `globals()` is this very dict. Inside a function, Python replaces the names by numbers and keeps the objects in an array, because that is faster. What the assignment does is the same: one pointer is written, and a counter in the object goes up by one.

## Explanation

The machine is four lines, since Python's own names and lists behave as they should. `list(values)` in `new` makes a list that belongs to the machine.

The groups come from the numbers of the objects, `id`, as in [the rows of a table](python-names-identity). Comparing the lists with `==` would put two names together that happen to hold the same numbers.

`match` reads well here, because each kind of step has its own form: `case ("append", name, value):` checks the word and takes the tuple apart at the same time.

## Afterwards

<details>
<summary>Which of these change a name, and which change an object: `b = a`, `b.append(1)`, `b[0] = 5`, `b = b + [1]`?</summary>

`b = a` and `b = b + [1]` tie the name `b` to another object. `b.append(1)` and `b[0] = 5` change the object, and every other name for it sees this.

</details>

<details>
<summary>After `a = [1]`, `b = a`, `a = a + [2]`: what is `b`?</summary>

`[1]`. The sum is a new list, and only `a` is tied to it.

</details>
