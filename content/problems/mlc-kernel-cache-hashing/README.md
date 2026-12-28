---
name: mlc-kernel-cache-hashing
title: The same kernel under other names
tags: [compilers, caches]
difficulty: Intermediate
---

## Statement

A compiler for GPUs makes a program of its own, a *kernel*, for each step of a network. That takes far longer than running it once. But a network with 48 equal layers needs the same kernels 48 times, only that the values have other names each time. So every kernel is kept, under a key that says what it computes. Two things can go wrong: the key contains something that does not matter, and everything is compiled again. Or it leaves out something that does matter, and the wrong kernel runs.

A program is a list of lines `(name, operation, *arguments)`, as in [the interpreter](mlc-numpy-interpreter-tensor-ir). Write two parts.

- `canonical(program)` gives every name a number: go through the lines in their order, and in each one through the arguments from left to right and then the result. A name that has not been seen gets the next number, from 0 on. Return the pair `(lines, order)`: a tuple of lines with numbers in place of the names, and a list with the names of the *inputs* in the order of their numbers. Inputs are names that no line makes.
- `Kernels(compile)` keeps kernels. `kernels.run(program, inputs)` returns the result of the last line. `inputs` is a dictionary of arrays. It calls `compile(lines, shapes)` only if there is no kernel yet for these lines and these inputs. `shapes` is a tuple with a pair `(shape, dtype)` for each input, in the order of `canonical`. What `compile` returns is called with the input arrays in that order.

### Example

Three calls. The second one has other names and the arguments in another order, and needs no new kernel. The third has another shape. `compile_kernel` is given, and prints when it works.

```python
kernels = Kernels(compile_kernel)
one = [("p", "mul", "x", "w"), ("y", "add", "p", "b")]
two = [("t", "mul", "weight", "h"), ("out", "add", "t", "bias")]
a = np.arange(3.0)
print(kernels.run(one, {"x": a, "w": a, "b": a}))
print(kernels.run(two, {"h": a + 1, "bias": a, "weight": a}))
print(kernels.run(one, {"x": a[:2], "w": a[:2], "b": a[:2]}))
print(canonical(two))
```

```text output
compiling for [(3,), (3,), (3,)]
[0. 2. 6.]
[0. 3. 8.]
compiling for [(2,), (2,), (2,)]
[0. 2.]
(((2, 'mul', 0, 1), (4, 'add', 2, 3)), ['weight', 'h', 'bias'])
```

### Rules

- An array of another shape or another `dtype` needs a kernel of its own. The numbers in the arrays do not matter.
- `inputs` may hold more than the program reads. What it does not read makes no difference.
- The order of the entries in `inputs` makes no difference.

### Hints

<details>
<summary>Hint 1: the numbers</summary>

A dictionary from name to number is enough, and its length is always the next number. `numbers.setdefault(name, len(numbers))` does both cases at once.

</details>

<details>
<summary>Hint 2: what can be a key</summary>

Tuples of numbers, texts and tuples can be the key of a dictionary, lists cannot. What are the two parts of the key here?

</details>

## Theory

### What belongs into the key

Everything that changes the machine code, and nothing else. The shapes do, because a kernel is made for a certain number of steps in its loops. The type of the numbers does, because `float16` and `float32` need different instructions. So does every option of the compiler and its version, if there are several. Names do not, and the numbers in the arrays do not either.

Giving names their numbers by the order in which they turn up brings all programs that differ only in their names to one form. The same trick is used wherever two things should count as equal if they differ in names alone. There is a limit to it: `(a + b) + c` and `a + (b + c)` get different keys, and so do two programs whose independent lines stand in another order. Then a kernel is compiled twice, which costs time but is never wrong.

## Explanation

The danger lies in the order of the inputs. The kernel knows its inputs only by number, so the arrays have to be handed over by the order of *this* program, and not by the order of the dictionary or of the program for which it was compiled.

Python compares tuples by their content, so a dictionary finds the kernel. A cache that lives on the disk, such as the one of CUDA or of `torch.compile`, writes the key as text and takes a hash such as SHA-256 as the name of the file.

This is why a changing length of the text is expensive for compiled models: each new shape is a new kernel. The way out is to round lengths up to a few sizes and fill the rest, or to compile a kernel that takes the length as an argument.

## Afterwards

<details>
<summary>What belongs into the key of a compiled kernel, and what does not?</summary>

The operations and how they are connected, the shapes and types of the inputs, the options and the version of the compiler. Not the names of the values, and not the numbers in the arrays.

</details>

<details>
<summary>Why does a model with compiled kernels become slow when every request has another length?</summary>

The shape is part of the key. Each new length needs new kernels, and compiling takes far longer than running. So lengths are rounded up to a few sizes.

</details>
