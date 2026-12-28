---
name: mlc-reverse-autodiff-graph-ir
title: A program that writes its own way back
tags: [compilers, autograd]
difficulty: Advanced
---

## Statement

An [autograd engine](dl-core-minimal-autograd-engine) runs the way back: it holds numbers and hands on gradients. A compiler does something else. It reads the way there, as a [list of lines](mlc-numpy-interpreter-tensor-ir), and *writes* the way back as more lines of the same kind. No number is computed at that time. What comes out is a program again, which can be looked at, made faster, or sent through the same function once more.

A line is a tuple `(name, operation, *arguments)`, and each name is written only once. These are the operations, where $g$ is the gradient of the result:

| line | gradient for the arguments |
| --- | --- |
| `add a b` | $g$ and $g$ |
| `sub a b` | $g$ and $-g$ |
| `mul a b` | $g \cdot b$ and $g \cdot a$ |
| `neg a` | $-g$ |
| `exp a` | $g \cdot$ the result of the line |
| `relu a` | $g \cdot$ `step a`, which is 1 where $a > 0$ and 0 elsewhere |
| `step a`, `ones a` | nothing goes further |

Write `backward(program, loss, wanted)`. `loss` is the name of a result, and `wanted` a list of names. Return the pair `(lines, gradients)`: the new lines, which are to run *after* those of the program, and a dictionary that says for each wanted name which line holds its gradient.

The first new line is `ones` of the loss: the loss changes with itself one to one. `run(program, inputs)` is given, and returns all values by name.

### Example

$f = (ab + a)^2$ at $a = 3$, $b = 2$, and then the third power of $x = 5$: since the result is a program, one can derive it twice.

```python
f = [("p", "mul", "a", "b"), ("s", "add", "p", "a"), ("f", "mul", "s", "s")]
lines, gradients = backward(f, "f", ["a", "b"])
values = run(f + lines, {"a": 3.0, "b": 2.0})
print({name: float(values[g]) for name, g in gradients.items()})

cube = [("square", "mul", "x", "x"), ("cube", "mul", "square", "x")]
lines, first = backward(cube, "cube", ["x"])
more, second = backward(cube + lines, first["x"], ["x"])
values = run(cube + lines + more, {"x": 5.0})
print(float(values[first["x"]]), float(values[second["x"]]))
```

```text output
{'a': 54.0, 'b': 54.0}
75.0 30.0
```

### Rules

- A name that is used several times gets the sum of all that comes back to it.
- No new line has a result that is of no use for a wanted gradient: where an argument does not depend on a wanted name, nothing is written for it.
- If the loss does not depend on a wanted name, its entry in `gradients` is `None`. If it depends on none of them, there are no new lines.
- All names are different. Those of a program that somebody wrote never begin with `%`, so `%0`, `%1`, … are free for you, except for those that an earlier call has used.
- The program that is passed in is not changed.

### Hints

<details>
<summary>Hint 1: write, do not compute</summary>

A small inner function helps: it appends a line for an operation and its arguments, and returns the new name. The gradient of a value is then the *name* of a line, and no number.

</details>

<details>
<summary>Hint 2: who depends on a wanted name?</summary>

One pass from the front tells it: a result does if one of its arguments does, or is a wanted name itself.

</details>

<details>
<summary>Hint 3: names for the second time</summary>

The number of all lines so far, the old ones and the new ones, is a number that no earlier call can have used.

</details>

## Theory

### Two ways to get a gradient program

An engine such as PyTorch's records the operations while they run, and walks back over the record. That works with every loop and every `if` of Python, but each step decides anew what to do. A compiler transforms the list once. Afterwards it has both ways in front of it, and can join lines, drop some, or change their order across the border between them.

### What the way back reads

Look at the lines that come out: `mul g b` reads `b`, and `exp` reads the result of the way there. Every such name has to be kept until then. In the list one can see exactly which ones: an `add` needs nothing from the way there, a `mul` needs both of its factors, and a `relu` needs only signs.

## Explanation

The function is the one of an engine, with names in place of numbers. That the last lines come first is already given by the order of the program: every line stands behind what it reads, so the walk from the end finds each gradient complete.

JAX works like this: `jax.grad` writes such a program, and `jax.make_jaxpr` prints it. PyTorch's `torch.compile` does it as well, before it hands both ways to the compiler. In both, the second derivative is the same transformation once more, as in the example.

## Afterwards

<details>
<summary>What does a compiler have that an engine does not, when it differentiates?</summary>

The way back as a program, before anything runs. It can fuse and drop lines, plan the memory over both ways, and differentiate the result again.

</details>

<details>
<summary>Which values of the way there must be kept for a multiplication, and which for an addition?</summary>

Both factors for a multiplication, because each is multiplied with the gradient of the other. None for an addition.

</details>
