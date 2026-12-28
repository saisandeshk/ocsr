---
name: mlc-numpy-interpreter-tensor-ir
title: Run a network that is a list, and forget what nobody needs
tags: [compilers, memory]
difficulty: Intermediate
---

## Statement

Before a compiler makes machine code out of a network, it writes the network down as a list of small steps, its *intermediate representation*. Each line has the name of a result, an operation, and the names of what it reads, and every name is written only once.

```text
h = matmul x w1
a = relu h
y = matmul a w2
```

Such a list can be run by a few lines of Python. It also shows the whole future: one can see after which line a value is never read again, and give its memory back at once.

A line is a tuple `(name, operation, *arguments)`. The operations are given in `OPS`. Write two functions.

- `last_uses(program, outputs)` returns a list with one entry for each line: the sorted names of the results that can go after this line, because no later line reads them. What stands in `outputs` never goes, and neither do the inputs, which belong to the caller.
- `run(program, inputs, outputs)` runs the lines in their order. `inputs` is a dictionary of arrays, and `outputs` a list of names. It returns the pair of a dictionary with the outputs, and the *peak*: the largest number of bytes that the results of the lines hold at one time.

### Example

Each result has 1,000 numbers of 8 bytes, and two of them at a time are enough. The second program adds the first result to the last one, so that it has to wait for all the others.

```python
x, w = np.ones((10, 100)), np.eye(100)
plain = [("a", "matmul", "x", "w"), ("b", "relu", "a"),
         ("c", "matmul", "b", "w"), ("d", "relu", "c")]
skip = plain[:3] + [("d", "add", "c", "a")]
for program in (plain, skip):
    print(last_uses(program, ["d"]), run(program, {"x": x, "w": w}, ["d"])[1])
```

```text output
[[], ['a'], ['b'], ['c']] 16000
[[], [], ['b'], ['a', 'c']] 24000
```

### Rules

- The result of a line and everything that the line reads are there at the same time.
- A result that no line reads and that is not an output goes right after its own line.
- What has gone is really given back: `run` keeps no other reference to it. A test measures the memory.
- A line may read the same name twice. `inputs` is not changed.

### Hints

<details>
<summary>Hint 1: from which end?</summary>

Go through the list from its last line to the first. When does a name turn up for the first time on this way?

</details>

<details>
<summary>Hint 2: the bytes</summary>

`array.nbytes` says how many bytes an array holds. Add those of a new result, look whether this is more than ever before, and only then subtract what goes.

</details>

## Theory

### Why every name is written only once

If a name could be written twice, the question "who reads this value last?" would need an answer for each of its values. With one line for each name, a name *is* a value. Compilers call this *static single assignment*. Most of what they do, from forgetting to fusing, begins with it.

### Why training needs more memory than use

While a finished network runs, each layer is needed only by the next one, so the peak stays at two results, however deep the network is. In training, the way back reads the results of the way there. The first layer is read again by the very last line, and all of them have to wait. That is why training a network takes so much more memory than using it.

## Explanation

On the way from the end, the first line that mentions a name is the last one that uses it. So one pass is enough, with a set of the names seen so far.

PyTorch without a compiler cannot look ahead. It frees a tensor when Python drops the last reference to it, and a variable in your function keeps its tensor until it is written again or the function ends. A compiler that has the list frees each one at the first possible moment. Many go a step further and give every value a fixed place in one block of memory before the program starts ([places for tensors that never meet](perf-memory-optimization)).

## Afterwards

<details>
<summary>How does one find the last line that reads a value?</summary>

By going through the program from its end. The first line in which the name turns up is the last one that uses it.

</details>

<details>
<summary>Why does a network need more memory in training than in use?</summary>

The way back reads the results of all layers. So each of them has to be kept until then, while in use the next layer is the only one that needs it.

</details>
