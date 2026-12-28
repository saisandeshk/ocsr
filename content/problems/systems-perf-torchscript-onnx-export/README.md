---
name: systems-perf-torchscript-onnx-export
title: What a recording of a program does not see (tracing)
tags: [compilers, serving]
difficulty: Advanced
---

## Statement

A model that has been trained in Python is often to run without Python, on a server or a phone. One way to get it out is to *record* it: run it once on an example, and let the numbers write down what is done with them. The recording is a list of steps, and that is all one needs to run it anywhere. It has one weakness, and whoever does not know it finds out late.

A line of the recording is a tuple `(name, operation, a, b)`, with the operation `"add"` or `"mul"`. `a` and `b` are names or plain numbers. The inputs are called `x0`, `x1`, …, and the result of line $i$, counted from 0, is `v0`, `v1`, ….

Write

- the class `Traced`: a number with a `value`, a `name`, and the `program` that it writes into, a list that all numbers of one recording share. `+` and `*` write a line and return a new `Traced`. The other side may be a plain number, also on the left. `>` compares the values and returns `True` or `False`, and writes down nothing.
- `trace(f, *example)`: runs `f` on the example, as `Traced` numbers, and returns the pair of the program and the place of the result: its name, or the number itself if `f` returned a plain one.
- `differs(f, example, others)`: records `f` on the tuple `example`, and returns those of the tuples in `others` for which the recording says something else than `f`.

`replay(program, result, *inputs)` is given and runs a recording.

### Example

The price of a parcel. More than 10 kilos cost half as much again. The recording of a parcel of 4 kilos has never heard of that.

```python
def price(weight):
    cost = weight * 2 + 5
    if weight > 10:
        cost = cost * 1.5
    return cost

program, result = trace(price, 4)
print(program, result)
print(price(20), replay(program, result, 20))
print(differs(price, (4,), [(1,), (10,), (11,), (20,)]))
```

```text output
[('v0', 'mul', 'x0', 2), ('v1', 'add', 'v0', 5)] v1
67.5 45
[(11,), (20,)]
```

### Rules

- `a` and `b` stand in a line in the order in which they stood in the program: `3 * x` has the number first.
- A number that comes out of a calculation without `Traced` numbers is a plain number, and appears in the line that uses it.
- `f` can return one of its inputs or a constant.
- Only `+`, `*` and `>` occur.

### Hints

<details>
<summary>Hint 1: a plain number on the left</summary>

For `3 * x`, Python first asks the 3, which knows nothing of `Traced`. Then it calls `x.__rmul__(3)`.

</details>

<details>
<summary>Hint 2: one method for both operations</summary>

All four methods do the same: compute the value, write a line, and return a new number with the next name. How many lines there are already tells which name is next.

</details>

## Theory

### What is lost

A recording holds what *happened*, and not what might have happened. When Python comes to the `if`, it needs a `True` or a `False`, and at this moment the recorder is no longer asked. The branch that was taken is in the recording, and nothing says that there was another one. A loop is the same: if it ran three times because the text had three words, the recording has three rounds for every text.

Everything that Python does with plain numbers is frozen in the same way. A `len(x)`, a random number, the time of day: what comes out is written down as a number.

### The other way

One can also read the *source* of the function and translate it, with its `if` and its loops. Then nothing is lost, but the translator has to understand everything that is written there, and Python lets people write a lot.

## Explanation

The class works because Python hands every `+` and `*` to the objects themselves. The function that is recorded does not know that it gets no real numbers.

`torch.jit.trace` and the older way to export to ONNX do this. If you give them further examples with `check_inputs`, they compare as `differs` does, and warn. The usual slips are an `if` on the shape of the input, and a model that was left in [training mode](dl-training-train-eval-mode), whose dropout is then recorded as well.

`torch.compile` records too, but it writes down which conditions it relied on, the *guards*: "the weight was not above 10". Before each run it checks them, and records anew if one does not hold. JAX does not let it come so far. There, an `if` on a recorded number is an error, and one has to write `jnp.where` or `lax.cond`, which exist in the recording.

## Afterwards

<details>
<summary>Why does a model that was exported by tracing give wrong answers for some inputs?</summary>

The recording holds only the branch that the example took. An `if` or a loop that depends on the numbers is not in it.

</details>

<details>
<summary>How do you find out whether a recording is right?</summary>

By comparing it with the original on other inputs, above all on those that should take another branch or have another length.

</details>
