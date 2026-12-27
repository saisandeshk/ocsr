---
name: python-oop-inheritance-duck-typing
title: One loop for every measure
tags: [python, classes, evaluation]
difficulty: Intermediate
---

## Statement

You want to know how good a model is: how often it is right, how far off it is on average, how long its answers are. All of these are computed in the same way. Go through the data in batches, keep some numbers, and at the end make one number of them. The loop should be written once, and a new measure should not touch it.

Write three classes and a function.

`Mean` is the base. It has two methods for the outside, `update(predictions, targets)`, which takes in a batch, and `value()`, which returns the mean over *all examples* so far. And it has one method for its children, `score(prediction, target)`, which says what a single example counts. In `Mean` itself, `score` raises a `NotImplementedError`.

`Accuracy(Mean)` counts 1 for each right prediction and 0 for the others. `MeanAbsoluteError(Mean)` counts the distance between the two numbers. Both only define `score`.

`evaluate(measures, batches)` takes a dict from names to measures, hands each batch to every one of them, and returns a dict from the names to their values. A batch is a pair `(predictions, targets)`.

`evaluate` must work for everything that has the two methods, whether it descends from `Mean` or not.

### Example

```python
class Largest:                       # no child of Mean
    def __init__(self):
        self.seen = []
    def update(self, predictions, targets):
        self.seen += predictions
    def value(self):
        return max(self.seen)

batches = [([1, 2, 3], [1, 2, 5]), ([4], [4])]
measures = {"right": Accuracy(), "off": MeanAbsoluteError(), "largest": Largest()}
print(evaluate(measures, batches))
```

```text output
{'right': 0.75, 'off': 0.5, 'largest': 4}
```

### Rules

- The last batch can be smaller than the others. The mean is over the examples and not over the batches.
- Without any example, `value()` returns `nan`.
- `batches` can be walked through only once.
- Two measures of the same class do not share their numbers.

### Hints

<details>
<summary>Hint 1: what do you have to keep?</summary>

A mean can be computed from two running numbers. Which ones? If you kept the mean of each batch, what would a small last batch do?

</details>

<details>
<summary>Hint 2: the base calls its children</summary>

In `Mean.update`, write `self.score(p, t)`. If `self` is an `Accuracy`, the method of `Accuracy` is called, although the line stands in `Mean`.

</details>

<details>
<summary>Hint 3: once only</summary>

If the outer loop goes over the measures and the inner one over the batches, the first measure uses up the data. Which loop has to be outside?

</details>

## Theory

### What a base class is good for

`Mean` holds what is the same for all: collecting, and dividing at the end. The children hold what differs, and nothing else. A new measure is three lines long, and it cannot get the counting wrong. The base says *when* something is done, and the children say *what*. This is called the *template method*.

It works because Python looks for `self.score` in the object's own class first, no matter in which class the call is written.

### What it is not needed for

`evaluate` never asks whether something is a `Mean`. It calls `update` and `value`, and whoever has these two fits. "If it walks like a duck and quacks like a duck, it is a duck", hence the name *duck typing*. A question such as `isinstance(measure, Mean)` would lock out `Largest` for no reason.

To write down for the reader and the editor what is expected, there is `typing.Protocol`:

```python
class Measure(Protocol):
    def update(self, predictions, targets) -> None: ...
    def value(self) -> float: ...
```

`Largest` fulfills it without knowing of it.

## Explanation

The sum and the number of examples are kept in `__init__`, so that each object has its own. They are divided only when somebody asks.

The mean of the means of the batches is wrong as soon as the batches differ in size. In the example, 2 of 3 and 1 of 1 would give 0.83 in place of 0.75. Many training programs print this number, and usually nobody notices, because only the last batch is smaller.

`NotImplementedError` in the base makes a forgotten method show itself at the first call. With `abc.ABC` and `@abstractmethod`, the object cannot even be made. This is stricter and a little more to write.

The library `torchmetrics` is built in this way, with `update` and `compute`. One loop, many measures.

## Afterwards

<details>
<summary>A method in a base class calls `self.score()`. Which `score` runs, if the object is of a child class?</summary>

The one of the child. Python looks in the class of the object first, not in the class where the call is written.

</details>

<details>
<summary>What does duck typing mean?</summary>

A function works with everything that has the methods it calls. It does not ask for the class.

</details>

<details>
<summary>Why is the mean of the accuracies of all batches not the accuracy?</summary>

A smaller batch would count as much as a large one. Add up the right answers and the examples, and divide at the end.

</details>
