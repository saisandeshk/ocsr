---
name: systems-perf-autocast-concept
title: "Autocast: 16 bits where they do no harm"
tags: [mixed-precision, pytorch, training]
difficulty: Beginner
---

## Statement

Mixed precision means that some operations run with 16 bits and others with 32. Matrix products take most of the time and bear 16 bits well. A softmax or a sum over many numbers does not: there, small errors add up, or a result leaves the range. In PyTorch nobody writes these casts by hand. `torch.autocast` looks up the name of each operation and brings its inputs to the right type.

Two sets are given:

| set | operations |
|---|---|
| `FP16_OPS` | `matmul`, `linear`, `conv2d`, `relu` |
| `FP32_OPS` | `softmax`, `log_softmax`, `layer_norm`, `batch_norm`, `cross_entropy`, `sum`, `mean`, `exp`, `log` |

- `should_run_in_fp16(op_name)` returns `True` or `False`.
- `autocast_dtype_for(op_name)` returns the name of the type, `"float16"` or `"float32"`.
- `autocast(op_name, op, *inputs)` calls the function `op` with the inputs in the right type, and returns its result.

### Example

The same matrix product and the same sum. The product comes back with 16 bits. The sum gets 32, although its input has only 16, and so it does not overflow.

```python
x = np.full((300, 300), 1.0, dtype=np.float32)
y = autocast("matmul", np.matmul, x, x)
print(y.dtype, y[0, 0])
print(np.sum(y, dtype=np.float16), autocast("sum", np.sum, y))
```

```text output
float16 300.0
inf 2.7e+07
```

### Rules

- An operation that is in neither set raises a `ValueError` with its name in it. Guessing would be worse.
- Only arrays of floats are cast. Whole numbers and booleans, such as the targets of a cross entropy or a mask, are passed on as they are. In float16, the word number 50 000 would become 49 984.
- The inputs themselves stay as they were.

### Hints

<details>
<summary>Hint 1: three answers, not two</summary>

A name can be in the first set, in the second or in none. Which of the three does `op_name in FP16_OPS` not tell apart?

</details>

<details>
<summary>Hint 2: what is a float?</summary>

`np.issubdtype(a.dtype, np.floating)` answers it for an array. What do you do with an input in each of the two cases?

</details>

<details>
<summary>Hint 3: call it</summary>

`*inputs` collects any number of arguments in a tuple. With the same star you can pass a list on as arguments.

</details>

## Explanation

The decision is made for each operation and not for the whole model, and the types change back and forth on the way. That is why `autocast` casts in both directions: a softmax after a matrix product gets its float16 scores as float32.

Integers are the trap. A cross entropy takes scores and targets, and targets are word numbers. From 2048 on, float16 cannot tell all neighboring whole numbers apart, so a cast would train the model on the wrong words.

PyTorch's lists are longer, and there is a third one: operations with several inputs, such as an addition, take the widest type among them. Whatever is on no list runs in the type of its inputs. The weights themselves stay in float32 the whole time. Only copies are cast, and PyTorch keeps these until the `autocast` block ends.

With bfloat16, the same lists are used. The range is no problem there, but the few digits are.

## Afterwards

<details>
<summary>Which operations run with 16 bits under autocast, and which do not?</summary>

Matrix products and convolutions do, as they take the most time. Softmax, norms, losses and sums over many numbers get 32 bits, because errors add up there or results leave the range.

</details>

<details>
<summary>Which inputs must never be cast to float16?</summary>

Whole numbers such as word numbers and targets. float16 cannot hold all whole numbers above 2048.

</details>
