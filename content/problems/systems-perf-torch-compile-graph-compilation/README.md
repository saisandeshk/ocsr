---
name: systems-perf-torch-compile-graph-compilation
title: Where the graph breaks
tags: [compilers, pytorch, kernels]
difficulty: Beginner
---

## Statement

PyTorch runs each line the moment Python reaches it, one kernel for each operation. `torch.compile` waits instead. It collects the operations into a *graph*, and only then writes kernels, so that neighbors [can be fused](inf-kernel-fusion-memory-savings). But some lines need the real numbers at once: a `print`, a `.item()`, an `if` that looks at a value. The compiler has to stop there, run what it has collected, let Python do the line, and begin a new graph. This is a *graph break*, and nothing is fused across it.

A program is a list of pairs `(name, kind)`, and there are three kinds:

| | |
| --- | --- |
| `"elementwise"` | treats each number by itself. It is fused with elementwise operations that stand directly beside it. |
| `"matmul"` | a kernel of its own |
| `"python"` | a line that breaks the graph. It is no kernel. |

Write two functions.

- `graphs(program)` returns the graphs, each a list of the pairs in it, without the lines that broke them.
- `kernels(program)` returns the kernels that the compiled program launches, in order. Each kernel is a list of the names in it.

### Example

One forgotten `print` splits a kernel in two. Without the compiler, each of the six operations would be a kernel.

```python
layer = [("linear", "matmul"), ("gelu", "elementwise"), ("print", "python"),
         ("dropout", "elementwise"), ("scale", "elementwise"),
         ("add", "elementwise"), ("out", "matmul")]
print(len(graphs(layer)), kernels(layer))
clean = [line for line in layer if line[1] != "python"]
print(len(graphs(clean)), kernels(clean))
```

```text output
2 [['linear'], ['gelu'], ['dropout', 'scale', 'add'], ['out']]
1 [['linear'], ['gelu', 'dropout', 'scale', 'add'], ['out']]
```

### Rules

- A graph without any operation does not exist. Two breaks in a row, or a break at the beginning or the end, add no empty graph.
- An empty program has no graphs and no kernels.
- `program` is not changed.

### Hints

<details>
<summary>Hint 1: cutting a list</summary>

Go through the lines with a list of graphs and the graph that you are filling. What happens at a break, and what has to happen once more after the last line?

</details>

<details>
<summary>Hint 2: when does an operation join its neighbor?</summary>

Only if both are elementwise and stand in the same graph. If you go through each graph on its own, the second condition holds by itself.

</details>

## Theory

### What a break costs

The kernel that was cut in two has to write its result to memory, and the next one reads it again. More important on small models: the GPU waits. While it works on one graph, Python prepares the next, and the queue never runs dry. At a break that reads a value, Python itself waits until the GPU is done, and then the GPU waits until Python has something new.

Breaks inside a loop over the layers multiply. One `print` in a block with 80 copies makes 80 breaks, and 81 graphs that are compiled one by one.

## Explanation

Both functions are the same pattern: go through a list, and either add to the last group or open a new one. `itertools.groupby` writes it in one line, and with a key that is true for `"python"` it cuts at breaks and also takes care of several in a row.

`kernels` goes through the graphs and not through the program. That is what keeps two elementwise operations apart that only a break separates.

The real compiler does more. It can put elementwise work at the end of the kernel of a matrix product, fuses along the branches of a graph and not only along a list, and keeps values that the backward pass needs. To see your breaks, call `torch._dynamo.explain(model)(x)`, or compile with `fullgraph=True`, which raises an error at the first one.

## Afterwards

<details>
<summary>What is a graph break?</summary>

A line that `torch.compile` cannot put into its graph, often because Python needs a real value there. The compiler runs what it has and begins a new graph after it.

</details>

<details>
<summary>Name two lines that often cause a graph break in a training loop.</summary>

`print(loss)` or `loss.item()`, and an `if` whose condition is the value of a tensor.

</details>
