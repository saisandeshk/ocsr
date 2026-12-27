---
name: dl-tensor-elementwise-ops
title: Arithmetic that stays in float32
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

Element by element, `a * b` is one line. What goes wrong without a word is the type of the result. In NumPy, whole numbers times `float32` weights give `float64`, and from there on every number of the network takes 8 bytes instead of 4. PyTorch stays in `float32`.

Write `add`, `sub`, `mul`, `div` and `power`. Each takes two arrays, works element by element with the usual broadcasting, and gives its result this type:

| `a` and `b` | `add`, `sub`, `mul`, `power` | `div` |
| --- | --- | --- |
| both whole numbers | whole numbers | `float32` |
| one of them float | the type of the float one | the same |
| both float | the wider of the two | the same |

### Example

The same product, once with NumPy's `*` and once with yours.

```python
weights = np.array([0.5, 0.25], dtype=np.float32)
counts = np.array([2, 4])
print((weights * counts).dtype, mul(weights, counts).dtype)
```

```text output
float64 float32
```

### Rules

- `a` and `b` hold whole numbers or floats. `b` may also be a single whole number, such as `2`.
- `div` never rounds down: 7 divided by 2 is 3.5, also for whole numbers.
- In `power`, whole numbers have exponents from 0 up.
- `a` and `b` stay as they were.

### Hints

<details>
<summary>Hint 1: when the type is decided</summary>

NumPy picks the type of the result from the types of the two inputs, before it computes anything. What do you have to change so that it picks the one you want?

</details>

<details>
<summary>Hint 2: only the floats have a say</summary>

As soon as one of the two is float, the whole numbers do not count for the type. So collect the types of the inputs that are float, and look at how many there are.

</details>

<details>
<summary>Hint 3: a helper for all five</summary>

Write a function that returns both inputs in the type they should share. `np.result_type` gives the wider of two float types. Each operation is then one line, and `div` has one more decision: what to do when neither of them is float.

</details>

## Theory

### Two answers to the same question

NumPy looks for a type that can hold every value of both inputs. An `int64` can be as large as $2^{63}$, and `float32` has only 24 binary digits, so NumPy goes on to `float64`.

PyTorch sorts the types by kind: booleans, then whole numbers, then floats. The higher kind wins, and the number of bytes counts only between two types of the same kind. A very large whole number may lose digits this way. In return, a count or a label never changes the type in which a network computes.

## Explanation

The type is settled before the arithmetic, in one helper. Changing the result afterwards, as in `(a * b).astype(np.float32)`, would compute in `float64` first, and it would also squeeze two `float64` inputs into `float32`.

For whole numbers, `div` goes to `float32` because that is PyTorch's default float type. NumPy's `/` gives `float64` there. The other way to divide, `//`, rounds down, and it turns an accuracy of 7 out of 8 into 0.

## Afterwards

<details>
<summary>An `int64` array times a `float32` array: which type comes out in NumPy, and which in PyTorch?</summary>

`float64` in NumPy, which wants a type that holds all values of both. `float32` in PyTorch, where a float type always wins over whole numbers.

</details>

<details>
<summary>What does PyTorch return for two whole-number tensors divided by `/`?</summary>

A `float32` tensor with the true quotient. `//` is the operation that rounds down.

</details>
