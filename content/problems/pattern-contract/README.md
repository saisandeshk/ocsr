---
name: pattern-contract
title: Does the replacement keep the promise? (Liskov substitution)
tags: [design-patterns, testing, software-engineering]
difficulty: Intermediate
---

## Statement

A program works with a queue. Somebody writes a quicker one, derives it from the old class, and all method names are right. Three weeks later, it loses an order, and only if exactly three were waiting. A type checker sees names and types. That a replacement *behaves* like the original is a different matter. Barbara Liskov put it in this way: whatever a program may rely on with the original must also hold with the replacement.

This can be tested automatically. Take the original as the truth, do the same things with both, and look for the first difference. If one tries all short sequences of calls, one finds not some failure or other, but the *shortest* one. This one is a gift for whoever has to repair it.

Write `first_difference(make, reference, calls, longest)`.

- `make` and `reference` are functions without arguments (or classes). Each returns a fresh object.
- `calls` is a list of possible calls. Each one is a tuple of the name of a method and its arguments, such as `("put", 3)` or `("take",)`.
- Go through all sequences of these calls with a length from 1 to `longest`, the short ones first, and those of the same length in the order of `calls`. Return the first one, as a list, in which the two objects behave differently, or `None`.

Two objects behave in the same way if each call returns equal values, or fails on both sides. If the reference raises an error, the replacement has to raise one of the same class or of a class derived from it.

### Example

```python
class Queue:
    def __init__(self):
        self.items = []
    def put(self, item):
        self.items.append(item)
    def take(self):
        return self.items.pop(0)

class QuickQueue(Queue):
    """Moves a mark, and cleans up only now and then."""
    mark = 0
    def take(self):
        item = self.items[self.mark]
        self.mark += 1
        if self.mark >= 2:
            self.items = self.items[self.mark :]
        return item

calls = [("put", "a"), ("take",)]
for longest in (5, 6):
    print(first_difference(QuickQueue, Queue, calls, longest))
```

```text output
None
[('put', 'a'), ('put', 'a'), ('put', 'a'), ('take',), ('take',), ('take',)]
```

The mark is not put back after cleaning up. With one or two entries, nobody notices.

### Rules

- Each sequence begins with two fresh objects.
- After an error, a sequence goes on with the same objects. Only an `Exception` counts as an error.
- If a method is missing in the replacement, this is an error as well (an `AttributeError`).
- The arguments are never changed by the calls. Returned values are compared with `==` right after the call.
- The tests try up to 20,000 sequences.

### Hints

<details>
<summary>Hint 1: all sequences in the right order</summary>

`itertools.product(calls, repeat=n)` returns all sequences of the length $n$, and in the order that is wanted here.

</details>

<details>
<summary>Hint 2: a value or an error</summary>

Write a small function that makes one call and returns what came out of it, in a form in which a value can be distinguished from an error. A method might also *return* an exception.

</details>

## Explanation

The well-known example is the square that is derived from the rectangle. Mathematically, every square is a rectangle. But whoever has a rectangle may set the width and rely on the height staying the same. A square cannot keep this. So the question is never "is it one?", but "does it keep what was promised?".

What may a replacement do differently? It may demand *less*, for example accept empty names where the original refused them. And it may promise *more*, for example always return the results in order. The opposite is forbidden in both cases. This test is stricter: it also complains if the replacement accepts something at which the original raises an error. That is right as long as the error is part of the promise, and it is one if somebody catches it. The list `calls` decides what belongs to the promise.

The same holds for errors. Whoever catches a `LookupError` also catches a `KeyError`, since this is a special case. The other way around, an error would get through that nobody has reckoned with.

Not everything can be seen in this way. If the replacement gives the same answers but takes a second for each, sends a mail on the side, or cannot be used by two threads, the test finds nothing.

The idea has grown into tools. Hypothesis for Python and QuickCheck for Haskell do not try all sequences but random long ones, and shorten a failure afterward until nothing can be left out. In teams, one writes a set of tests *for the interface*, and runs it on each implementation, also on the small fake one that is used in the other tests. A fake store that behaves differently from the real one makes all tests worthless that rely on it.

If the reference is a slow, plain version and the replacement a quick one, you know this method already. It is how [the tests of many problems here](cons-linearizable) work.

## Afterwards

<details>
<summary>What does the substitution principle of Liskov demand?</summary>

A subtype must keep everything that a program may rely on with the original type, not only the names and types of the methods.

</details>

<details>
<summary>What may a subtype demand and promise compared with its original?</summary>

It may demand the same or less, and promise the same or more.

</details>

<details>
<summary>Why is it useful to try short sequences first when looking for a failure?</summary>

The first one that is found is then the shortest, and it contains nothing that has nothing to do with the failure.

</details>
