---
name: python-oop-methods-attributes
title: Where does this attribute come from?
tags: [python, classes]
difficulty: Intermediate
---

## Statement

`model.rate` looks like a look into one place. It is a search. Python looks into the object itself first, then into its class, then into the classes above it, in a fixed order. The first place that has the name wins. If you know the place, you know who else sees a change.

Write `where(obj, name)`. It returns a pair: the place where the attribute is found, and what stands there. The place is the text `"object"` if the object has it itself, and otherwise the name of the class. If no place has it, raise an `AttributeError`.

```text
model ----> {"rate": 0.5}                 "object"
  |
  v
Linear ---> {"forward": ...}              "Linear"
  |
  v
Module ---> {"rate": 0.1, "train": ...}   "Module"
```

### Example

```python
class Module:
    rate = 0.1
    def train(self): ...

class Linear(Module):
    def forward(self): ...

model = Linear()
print(where(model, "rate"), where(model, "train")[0], where(model, "forward")[0])
model.rate = 0.5
print(where(model, "rate"), where(Linear(), "rate"))
```

```text output
('Module', 0.1) Module Linear
('object', 0.5) ('Module', 0.1)
```

### Rules

- A method is returned as it stands in the class, as an ordinary function.
- With several parents, the order is the one that Python uses.
- Attributes that every object has, such as `__repr__`, are found in the class `object`.
- `getattr` and `hasattr` are not used, since they do the search for you.

### Hints

<details>
<summary>Hint 1: what stands in one place</summary>

`vars(obj)` returns the dict of the object, and `vars(SomeClass)` the one of a class. Neither looks any further.

</details>

<details>
<summary>Hint 2: the order of the classes</summary>

`type(obj).__mro__` is a tuple of all classes that are searched, in the right order, from the class of the object up to `object`.

</details>

## Theory

### Reading searches, writing does not

`model.rate` searches. `model.rate = 0.5` writes to the object, always, whatever the classes hold. So after the assignment there are two attributes of that name, and the one of the object hides the other. `del model.rate` removes it, and the one of the class can be seen again.

`model.count += 1` is both: it reads, perhaps from the class, and writes to the object. The class keeps its old value.

### From a function to a method

In the class stands an ordinary function with `self` as its first parameter. If you get it by way of an object, `model.train`, Python hands you a *bound method*: the function together with the object. Calling it puts the object in the first place. `model.train()` and `Module.train(model)` are the same call.

### Several parents

For `class C(A, B)`, the order is C, A, B, and what is common to both comes after both. Python works it out once, when the class is made. It is called the *method resolution order*.

## Explanation

The function goes through the places in order and returns at the first hit: `[("object", vars(obj)), …]` for the object and then one for each class in `__mro__`.

The real search has two more rules. A `property` in the class goes before the dict of the object, because otherwise one could not protect an attribute. And if nothing is found, Python calls `__getattr__`, if the class has one. PyTorch does this: `model.weight` does not stand in `vars(model)` but in the dict `model._parameters`, and `Module.__getattr__` looks there.

Objects of some types, such as numbers or classes with `__slots__`, have no dict at all. `vars(5)` raises a `TypeError`.

## Afterwards

<details>
<summary>`class A: x = 1`, `a = A()`, `a.x = 2`. What is `A.x`, and what happens after `del a.x`?</summary>

`A.x` is still 1, since assignment writes to the object. After the `del`, `a.x` is 1 again, from the class.

</details>

<details>
<summary>What is the difference between `Module.train` and `model.train`?</summary>

The first is the function as it stands in the class. The second is a bound method: the same function with `model` as its first argument.

</details>
