---
name: dl-tensor-tensor-creation-dtype
title: Floats become float32
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

The weights of a network are `float32`: 4 bytes for each number, good for about 7 decimal digits. NumPy turns a Python `1.5` into `float64`, which takes twice the memory. PyTorch has a rule against this: numbers with a decimal point become `float32`, unless you ask for another type.

Write four functions that make arrays by this rule.

| Function | What it returns |
| --- | --- |
| `make_tensor(data, dtype=None)` | the numbers in `data`, which is a number or a nested list |
| `zeros(shape, dtype=None)` | zeros in this shape |
| `ones(shape, dtype=None)` | ones in this shape |
| `arange(start, stop, step=1, dtype=None)` | `start`, `start + step`, and so on, without `stop` |

### Example

A batch of inputs becomes `float32`. The labels are whole numbers, and stay whole.

```python
inputs = make_tensor([0.5, 1.5])
labels = make_tensor([3, 0, 7])
print(inputs.dtype, labels.dtype)
```

```text output
float32 int64
```

### Rules

- A `dtype` that is given always counts, also when it is `np.float64`.
- Without one, `zeros` and `ones` are `float32`. In the other two, a single number with a decimal point makes the whole result `float32`, as in `make_tensor([1, 2.5])`. Whole numbers and booleans keep the type that NumPy gives them.
- No digit is lost that the type can hold: `make_tensor([16777217.0], dtype=np.float64)` still holds `16777217.0`. In `float32` that number does not exist.

### Hints

<details>
<summary>Hint 1: what NumPy makes of it</summary>

Look at the `dtype` of `np.array([1.5])`, `np.array([1])` and `np.array([1, 2.5])`. For which of them does PyTorch decide otherwise?

</details>

<details>
<summary>Hint 2: one rule, one place</summary>

All four functions end with the same decision. A small function that takes a finished array and the `dtype` that was asked for can make it for all of them.

</details>

<details>
<summary>Hint 3: the order of the steps</summary>

Let NumPy make the array first, in the type it likes. `np.issubdtype(array.dtype, np.floating)` says whether it holds floats. Then change the type once, straight to the one that is wanted, so that nothing passes through `float32` on its way to `float64`.

</details>

## Theory

### What 4 bytes can hold

A `float32` has 32 bits: one for the sign, 8 for the exponent and 23 for the digits. A leading 1 is not stored, so there are 24 binary digits. Whole numbers up to $2^{24} = 16777216$ all fit, and the next one, $2^{24} + 1$, needs a 25th digit. It is rounded to `16777216.0`.

Rounding changes a number by at most one part in $2^{24}$, about $6 \cdot 10^{-8}$ of its size. The steps of training are far coarser than that, so the 4 bytes that `float64` adds for each number buy nothing. For an embedding table of 50,257 tokens with 768 numbers each they would add 154 MB.

## Explanation

NumPy finds the shape and a first type, and one helper applies the rule. It changes the type a single time. Whoever writes `np.array(data, dtype=np.float32)` first and then `.astype(dtype)` gets the right type with wrong digits, because the round trip through `float32` has already rounded them.

`torch.tensor` treats lists this way, but a NumPy array keeps its type: `torch.tensor(np.array([1.5]))` is `float64`. This is where most errors of the form "expected Float but found Double" come from.

## Afterwards

<details>
<summary>Which types does PyTorch give to `[1.5, 2.5]`, `[1, 2]` and `[True, False]`?</summary>

`float32`, `int64` and `bool`. Only for the floats does it differ from NumPy, which takes `float64`.

</details>

<details>
<summary>What is the first whole number that `float32` cannot hold, and why?</summary>

$2^{24} + 1 = 16777217$. A `float32` has 24 binary digits, and this number needs 25.

</details>

<details>
<summary>You build a tensor from a NumPy array of floats, and the first layer complains about `Double`. What happened?</summary>

NumPy made the array `float64`, and PyTorch keeps the type of an array. Change it once, with `.astype(np.float32)` or `.float()`, where the data comes in.

</details>
