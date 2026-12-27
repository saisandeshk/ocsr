---
name: python-errors-with-context-managers
title: Change it, and put it back
tags: [python, context-managers, errors]
difficulty: Intermediate
---

## Statement

For a test you want the model to run without dropout, and afterwards it should be as before. So you write `model.dropout = 0`, run the test, and write back the old value. Then the test fails with an error, the last line never runs, and the model trains without dropout from then on. Nobody notices for a week.

`with` is made for this. What stands behind it is told when the block begins and when it ends, *however* it ends.

Write `temporarily(obj, **changes)`, to be used like this:

```python
with temporarily(model, dropout=0.0, training=False):
    evaluate(model)
```

For the length of the block, the attributes of `obj` have the new values. Afterwards, all of them are as they were, also if there was an error in the block, and the error comes out as usual.

### Example

```python
class Model:
    dropout = 0.1

model = Model()
with temporarily(model, dropout=0.0, note="test") as inside:
    print(model.dropout, model.note, inside is model)
print(model.dropout, hasattr(model, "note"))

try:
    with temporarily(model, dropout=0.5):
        raise ValueError("something went wrong")
except ValueError:
    print(model.dropout)
```

```text output
0.0 test True
0.1 False
0.1
```

### Rules

- `as` gives the object itself.
- An attribute that did not exist before does not exist afterwards.
- An attribute that the object only had from its class, like `dropout` above, comes from the class again afterwards.
- Two such blocks can be nested, also for the same attribute.

### Hints

<details>
<summary>Hint 1: a generator with one yield</summary>

`contextlib.contextmanager` makes a context manager out of a generator function. What stands before the `yield` happens at the beginning of the block, what stands behind it at the end. What must be around the `yield`, so that the end also comes after an error?

</details>

<details>
<summary>Hint 2: what did the object have itself?</summary>

`vars(obj)` returns the dict with the attributes that the object has itself, without those of its class. Which of the changed names are in it, and with which value? For those that are not, the end is a `delattr`.

</details>

## Theory

### What with does

```python
with manager as name:
    body
```

calls `manager.__enter__()` and ties its result to `name`. Then the body runs. At the end, `manager.__exit__(type, error, traceback)` is called, with three times `None` if there was no error. If it returns something true, the error is taken as dealt with and disappears. This is rarely what one wants.

### Things that have an end

Files are closed, locks released, connections given back, clocks stopped, directories changed back. In all these cases there is a second half that must not be forgotten, and that belongs to the first. `try … finally` does the same, but everyone who uses the thing has to write it again each time. A context manager writes it once.

In PyTorch, `torch.no_grad()` is one, and `torch.autocast` as well.

## Explanation

`finally` runs after a normal end, after an error, and also after a `return` or `break` in the block. The error goes on by itself, since nothing catches it.

The old values are taken from `vars(obj)` and not with `getattr`. `getattr(model, "dropout")` returns 0.1 from the class, and writing it back with `setattr` would give the object an attribute of its own. If somebody changes `Model.dropout` later, this one model would not follow.

The old values are read before the first change. If one of the changes fails, for instance because an attribute is read-only, those before it must be undone as well. This is why the changes stand inside of the `try`.

For tests, `unittest.mock.patch.object` and the `monkeypatch` of pytest do the same.

## Afterwards

<details>
<summary>What does a `with` guarantee?</summary>

That the second half runs when the block is left, whether it ended normally, with an error, or with a `return`.

</details>

<details>
<summary>What does `contextlib.contextmanager` do with a generator function?</summary>

It makes a context manager of it: everything up to the `yield` runs at the beginning of the block, everything behind it at the end.

</details>

<details>
<summary>In a generator with one `yield`, why do you need `try … finally` around it?</summary>

An error in the block is raised at the `yield`. Without `finally`, the lines behind it would be skipped.

</details>
