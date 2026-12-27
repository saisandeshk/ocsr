---
name: dl-tensor-tensor-shape-dtype-device
title: Shape, type and device have to fit
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

Most of the first errors in a training script come before anything is learned: a batch has the wrong shape, the wrong type, or lies on another device than the model. A tensor can say all three about itself.

NumPy arrays have a shape and a type but know only one device, so here the device is a string beside the array, such as `"cpu"` or `"cuda:0"`. Write three functions.

| Function | What it does |
| --- | --- |
| `make_tensor_meta(arr, device="cpu")` | describes the array: a dictionary with `"shape"`, `"dtype"` and `"device"` |
| `cast_floats_to_tensor_default(arr)` | turns `float64` into `float32`, and hands on everything else as it is |
| `check_same_device(device_a, device_b)` | raises a `ValueError` when the two differ |

### Example

A batch of images as NumPy made it. The labels are whole numbers and have to stay so.

```python
images, labels = np.zeros((32, 784)), np.zeros(32, dtype=np.int64)
print(make_tensor_meta(images))
for batch in (images, labels):
    print(cast_floats_to_tensor_default(batch).dtype)
```

```text output
{'shape': (32, 784), 'dtype': 'float64', 'device': 'cpu'}
float32
int64
```

### Rules

- `"shape"` is a tuple and `"dtype"` a string, such as `"float32"`.
- Only `float64` is changed. Whole numbers, booleans, `float32` and `float16` come back as the same array, not as a copy.
- A `float64` array stays as it was, and its `float32` twin is a new array.
- The message of the error names both devices. Devices are compared as they are written: `"cuda:0"` and `"cuda:1"` differ. Without a difference, `check_same_device` returns `None`.

### Hints

<details>
<summary>Hint 1: what the array knows</summary>

Look at `arr.shape` and `arr.dtype`. One of the two already has the form that is asked for. What turns the other into a string?

</details>

<details>
<summary>Hint 2: which arrays to leave alone</summary>

`arr.astype(np.float32)` changes any array, also the labels. On which condition is it wanted here?

</details>

<details>
<summary>Hint 3: a message that helps</summary>

Whoever reads the error wants to know which two devices met. An f-string can hold both names.

</details>

## Theory

### Why labels stay whole

A label is used as an index: the loss looks up the score at position `label`, and an embedding looks up the row of a token. Position 3.0 does not exist, so PyTorch refuses floats there with `expected scalar type Long`. That is why a function that prepares a batch must not cast everything it is given.

### Why the device counts

A processor can only compute with numbers in its own memory. For two tensors on different devices, PyTorch would have to copy one of them first, and such a copy in every step of a loop makes training slow without a sign of why. So it raises an error, and you decide with `.to(device)`, once, where the batch comes in.

## Explanation

The type is compared with exactly one other, `np.float64`. Testing for "any float" would also widen `float16`, which someone has chosen in order to save memory. Returning the same array when there is nothing to do is what `tensor.to(...)` does as well: asked for the type and device a tensor already has, it returns the tensor itself.

## Afterwards

<details>
<summary>Which types do the inputs and the labels of a classifier have?</summary>

Inputs are `float32`, the type of the weights. Labels are `int64`, because they are used as indices.

</details>

<details>
<summary>How many bytes does a batch of 32 images of 3 by 224 by 224 take in `float32`?</summary>

`32 * 3 * 224 * 224` = 4,816,896 numbers of 4 bytes each: 19,267,584 bytes, about 19 MB. In `float64` it would be twice that.

</details>
