---
name: python-oop-dunder-methods
title: An object that feels built in
tags: [python, classes, data-model]
difficulty: Intermediate
---

## Statement

`len(x)`, `3 in x`, `for i in x`, `x == y`, `x & y`: these work for lists and sets, and they can work for your own classes. Python translates each of them into a call of a method with a special name, two underscores before and after it. If your class has the method, the object behaves like a built-in one.

Write the class `Span`, a stretch of a text or a list from `start` up to, but not including, `stop`. A program that marks names in sentences works with thousands of them.

| expression | result |
| --- | --- |
| `Span(2, 5)` | with the attributes `start` and `stop`; a `ValueError` if `stop` lies before `start` |
| `repr(span)` | `'Span(2, 5)'` |
| `len(span)` | 3 |
| `4 in span` | `True`, and `5 in span` is `False` |
| `list(span)` | `[2, 3, 4]` |
| `span == Span(2, 5)` | `True`; two of the same stretch are equal |
| `{span}`, `names[span]` | it can stand in a set and be the key of a dict |
| `Span(2, 5) & Span(4, 9)` | `Span(4, 5)`, what both have in common, or `None` |

### Example

```python
words = "The Eiffel Tower is in Paris".split()
tower = Span(1, 3)
print(tower, len(tower), [words[i] for i in tower], 3 in tower)
print(tower & Span(2, 6), tower & Span(4, 6), tower == Span(1, 3))
labels = {tower: "place"}
print(labels[Span(1, 3)])
```

```text output
Span(1, 3) 2 ['Eiffel', 'Tower'] False
Span(2, 3) None True
place
```

### Rules

- An empty stretch, `Span(4, 4)`, is allowed. It has nothing in common with any other.
- Compared with something that is no `Span`, it is not equal, and there is no error.
- Equal spans count as one in a set.

### Hints

<details>
<summary>Hint 1: the names</summary>

`__init__`, `__repr__`, `__len__`, `__contains__`, `__iter__`, `__eq__`, `__hash__`, `__and__`. Each gets `self`, and the ones with a partner get it as the second argument.

</details>

<details>
<summary>Hint 2: equal things need equal numbers</summary>

A set finds things by a number, `hash(x)`. If two spans are equal, their numbers have to be equal. From which two things can you compute it? Tuples have a hash already.

</details>

<details>
<summary>Hint 3: what two stretches have in common</summary>

It begins where the later one begins and ends where the earlier one ends. When is nothing left?

</details>

## Theory

### Python asks, your class answers

`len(x)` calls `type(x).__len__(x)`. `a == b` calls `a.__eq__(b)`. If that returns `NotImplemented`, it means "I do not know this", and Python asks the other side, `b.__eq__(a)`. If both do not know, they are not equal. This is why one returns `NotImplemented` for foreign things, and not `False`: the other class might know more.

### Equality and hash belong together

As soon as a class has an `__eq__`, Python takes its `__hash__` away. The reason is the rule for sets and dicts: what is equal must have the same hash, or it will not be found. If you define when two objects are equal, you also have to say how the number comes about.

And the number must not change as long as the object is in a set. An object whose `start` is changed after it was put in lies in the wrong place, and nobody will ever find it there.

## Explanation

`range` does half of the work: `iter(range(self.start, self.stop))` and `i in range(…)` are right for all cases, also for empty stretches.

`hash((self.start, self.stop))` hands the work to the tuple. It takes the same two values that `__eq__` compares.

`__bool__` is not defined here, and then Python uses `__len__`: an empty span counts as false. This is why `if common:` after `common = a & b` is not the same as `if common is not None`.

For classes that mainly hold data, `@dataclass(frozen=True, order=True)` writes `__init__`, `__repr__`, `__eq__`, `__hash__` and the comparisons for you, and forbids changes. It is worth writing them by hand once, to know what it does.

## Afterwards

<details>
<summary>What must hold for two objects that are equal, so that sets and dicts work?</summary>

They must have the same hash, computed from the same things that the comparison uses.

</details>

<details>
<summary>Why does `__eq__` return `NotImplemented` for something of another type, and not `False`?</summary>

Python then asks the other object, which may know how to compare. If neither knows, the result is `False`.

</details>

<details>
<summary>A class has `__len__` and no `__bool__`. When does an object of it count as false?</summary>

When its length is 0.

</details>
