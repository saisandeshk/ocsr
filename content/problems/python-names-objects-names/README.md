---
name: python-names-objects-names
title: Who points at this object?
tags: [python, objects, names]
difficulty: Beginner
---

## Statement

In Python, a name is not a box that holds a value. It is a label tied to an object, and one object can have many labels. `b = a` ties a second label to the same object. It copies nothing.

All names of a module stand in a dict, which `globals()` returns: the name as the key, the object as the value. With such a dict you can ask the question the other way round: which names lead to this object?

Write `names_of(obj, namespace)`. It returns a list of all names in the dict `namespace` that are tied to *exactly this* object, in alphabetical order. An object that only looks the same does not count.

```text
a ----+
      +--> [1, 2]        names_of(a, ...)  ->  ["a", "b"]
b ----+

c -------> [1, 2]        equal, but another list
```

### Example

```python
a = [1, 2]
b = a
c = [1, 2]
print(names_of(a, {"b": b, "c": c, "a": a}))
print(names_of(c, {"b": b, "c": c, "a": a}))
print(names_of([1, 2], {"a": a, "c": c}))
```

```text output
['a', 'b']
['c']
[]
```

### Rules

- The objects can be anything: lists, numbers, functions, arrays. Comparing two NumPy arrays with `==` gives an array and not a yes or no, so a comparison of values would fail there.
- `True`, `1` and `1.0` are equal, and they are three objects.
- `namespace` is not changed.

### Hints

<details>
<summary>Hint 1: two kinds of the same</summary>

`==` asks whether two objects are worth the same. Another operator asks whether they are one and the same object. Which one do you need?

</details>

<details>
<summary>Hint 2: names and objects together</summary>

`namespace.items()` returns pairs of a name and an object. Collect the names for which the question from hint 1 has the answer yes, and sort them.

</details>

## Theory

### What an assignment does

`a = [1, 2]` does two things. It makes a list somewhere in memory, and it ties the name `a` to it. `b = a` does only the second: it looks up what `a` is tied to, and ties `b` to the same. `a = "hello"` afterwards moves the label `a` to another object. `b` does not notice, and the list is still there.

An object disappears when no label leads to it any more. Python counts them. When the count reaches 0, the memory is freed at once.

### The number of an object

`id(x)` returns a number that belongs to one object as long as it exists. In the usual Python it is the address in memory. `a is b` is the same question as `id(a) == id(b)`, and it is faster and clearer. After an object has disappeared, a new one can get the same number. So never keep an `id` for longer than its object.

## Explanation

`is` never looks into the objects, so it works for everything and takes no time, even for lists with a million entries.

With `==` the function would return `c` too, and it would find the name of `True` for `1`. For NumPy arrays, `value == obj` is an array, and `if` refuses it with "the truth value of an array is ambiguous".

You will meet the same question when a program uses more memory than it should. The module `gc` in the standard library has `gc.get_referrers(obj)`, which returns everything that still points at an object.

## Afterwards

<details>
<summary>What does `b = a` do if `a` is tied to a list?</summary>

It ties the name `b` to the same list. Nothing is copied, and a change through one name can be seen through the other.

</details>

<details>
<summary>What is the difference between `==` and `is`?</summary>

`==` compares the values of two objects. `is` asks whether both names lead to one and the same object.

</details>
