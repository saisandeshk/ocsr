---
name: systems-perf-flops-estimation
title: An array that counts its own work
tags: [numpy, counting, python]
difficulty: Advanced
---

## Statement

How many operations does this function do? For one matrix product, a pencil is enough. For a whole model, one would rather let the program say it. There is a way that needs no change in the function: give it arrays that look like all others, and write down everything that is done with them.

NumPy has a door for that. All its elementwise functions, `+`, `*`, `np.exp`, `np.maximum` and so on, are objects called *ufuncs*, and `@` is one too. If one of the inputs belongs to a class with a method `__array_ufunc__`, NumPy does not compute anything. It calls this method instead:

```python
def __array_ufunc__(self, ufunc, method, *inputs, **kwargs):
```

`ufunc` is the function, such as `np.add` or `np.matmul`. `method` says how it was called: `"__call__"` in the usual case, and `"reduce"` for a sum or a maximum over an axis, as in `x.sum(axis=0)`. The method has to compute the result itself and return it.

Write `count(f, *arrays)`. It calls `f` with the arrays and returns the pair of its result and the number of operations that were done:

| what is done | operations |
| --- | --- |
| a product `a @ b` | 2 for each entry of the result, times the length of the axis that is summed over |
| any other ufunc | 1 for each entry of the result |
| `reduce` | 1 for each entry that is joined to another: size of the input minus size of the result |

Everything else, such as `reshape`, `.T` and indexing, only moves numbers and is free.

### Example

A small network, and an attention that was written without any thought of being counted.

```python
def network(x, A, B):
    return np.maximum(x @ A, 0) @ B

def attention(x):
    e = np.exp(x @ x.T / np.sqrt(x.shape[1]))
    return e / e.sum(axis=1, keepdims=True) @ x

rng = np.random.default_rng(0)
arrays = [rng.normal(size=shape) for shape in ((5, 10), (10, 20), (20, 3))]
print(count(network, *arrays)[1])
result, work = count(attention, rng.normal(size=(100, 16)))
print(result.shape, work)
```

```text output
2700
(100, 16) 679900
```

### Rules

- The result of `f` is that of ordinary arrays, and comes back as an ordinary `np.ndarray` (or a number).
- Work on arrays that are *not* passed in, but made inside of `f` and never joined with them, need not be counted.
- Changes in place, such as `x += 1`, are allowed inside of `f` and are counted like `x + 1`. The arrays that were passed in do not change by that.
- Every call of `count` begins at 0.

### Hints

<details>
<summary>Hint 1: a class that is an array</summary>

A subclass of `np.ndarray` needs no code of its own but this one method. `x.view(Counted)` makes a counted array out of an ordinary one, without copying it, and `np.asarray(x)` is the way back.

</details>

<details>
<summary>Hint 2: the danger of going in circles</summary>

If you call the ufunc with the counted arrays again, NumPy calls your method again, forever. So first turn all inputs into ordinary arrays. Then `getattr(ufunc, method)(*inputs, **kwargs)` does the real work.

</details>

<details>
<summary>Hint 3: passing it on</summary>

The result has to be a counted array too, or the next step will not be seen. For changes in place, NumPy passes `out=(x,)` in `kwargs`, and this has to be turned into an ordinary array as well.

</details>

## Theory

### Why this works for code that knows nothing of it

The function `f` contains `x @ A` and `np.exp`. It does not say which class `x` has. Python and NumPy look at the objects when the line runs, and ask them what to do. So one can slip in objects that behave the same and do something on the side. The technique has many names, *tracing* among them, and large tools are built on it: PyTorch counts operations like this, JAX writes down a whole program by running it once with such arrays, and [compilers](systems-perf-torch-compile-graph-compilation) begin with the same step.

### What the number is worth

The count tells how much work there is, and not how long it takes. A product of large matrices reaches a good part of the speed of a chip, a loop over small arrays a hundredth of it. And an `exp` costs many times as much as an addition, but counts the same here. For large models, all of this hardly matters, since more than 99 % of the work is in products of matrices.

## Explanation

The counter lives in the class for the time of a call. That is short, and two counts at the same time, in two threads, would mix. A cleaner way is a counter that every counted array carries along and hands on to its results. NumPy has a second door for that, `__array_finalize__`.

`x.view(Counted)` shares its memory with the original. So `x += 1` inside of `f` would change the array of the caller. The copy before the call prevents it.

## Afterwards

<details>
<summary>How can one count what a function does with an array without changing the function?</summary>

Give it an object that behaves like an array and is told about every operation. In NumPy, that is a subclass with the method `__array_ufunc__`.

</details>

<details>
<summary>How many operations does the product of an (m, k) and a (k, n) matrix take?</summary>

2mnk: for each of the mn results, k multiplications and k additions.

</details>
