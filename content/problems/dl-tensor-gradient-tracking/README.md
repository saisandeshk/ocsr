---
name: dl-tensor-gradient-tracking
title: What a result inherits from its inputs
tags: [deep-learning, tensor-ops]
difficulty: Beginner
---

## Statement

The weights of a model carry a mark, `requires_grad=True`: record what happens to me, I want a gradient. You never set it on a result. Every operation passes it on, and so the loss at the end knows that it depends on the weights.

Here a tensor is a dictionary with three entries: `"data"`, an array, `"device"`, a string, and `"requires_grad"`, a boolean. Write four functions that make such records. What they inherit is all there is to it:

| Function | `"data"` | `"device"` | `"requires_grad"` |
| --- | --- | --- | --- |
| `make_tensor_record(data, device, requires_grad)` | `data` itself | as given | as given |
| `add_records(a, b)` | the sum, a new array | the one they share | `True` if `a` or `b` has it |
| `detach_record(rec)` | the same array | the same | `False` |
| `to_device_record(rec, device)` | a copy | the new one | the same |

### Example

A weight plus a constant. The sum needs a gradient because the weight does.

```python
weight = make_tensor_record(np.array([1.0, 2.0]), requires_grad=True)
shift = make_tensor_record(np.array([10.0]))
total = add_records(weight, shift)
print(total["data"], total["requires_grad"])
print(detach_record(total)["requires_grad"])
```

```text output
[11. 12.] True
False
```

### Rules

- In `make_tensor_record`, the device is `"cpu"` and `requires_grad` is `False` unless they are given.
- `add_records` raises a `ValueError` when the devices differ. The two arrays broadcast.
- `detach_record` copies nothing: whoever writes into its data also changes the original.
- `to_device_record` returns `rec` itself when it is already on that device.
- No function changes a record that it is given.

### Hints

<details>
<summary>Hint 1: a new record each time</summary>

`detached = rec` gives the same dictionary a second name. What happens to `rec` when you set `detached["requires_grad"] = False`?

</details>

<details>
<summary>Hint 2: same array or copy</summary>

A new dictionary can hold the same array as the old one. For which of the functions is that what you want, and which one needs `.copy()`?

</details>

<details>
<summary>Hint 3: when one of two has the mark</summary>

Go through the four cases for `a` and `b`. The result is `False` in only one of them. Which operator does that?

</details>

## Theory

### Why the mark has to travel

For $z = w + c$ and a loss $L$ that depends on $z$, the chain rule gives

$$\frac{\partial L}{\partial w} = \frac{\partial L}{\partial z} \cdot \frac{\partial z}{\partial w}$$

To find the gradient of $w$, you need the gradient of $z$ first. So whatever is computed from a tensor that needs a gradient needs one as well, up to the loss. If none of the inputs has the mark, there is nothing to find behind the result. PyTorch then records nothing, which saves the memory that the record would take.

### What detaching cuts

`detach()` gives you the numbers without their history. For the chain rule the result is a constant, and no gradient flows through it. That is what you want for a target that the network is not to pull toward itself, or for a loss that you keep in a list: with its history, each entry would hold on to all the intermediate results of its step.

## Explanation

Each function builds a new dictionary, and the only question is whether the array inside is new. An addition has to make one. Detaching does not, which makes it cheap, and also means that `x.detach().zero_()` empties `x`. Another device has its own memory, so the numbers have to be copied there.

The real `.to(device)` differs in one point. Moving is an operation that is recorded like any other, so a gradient flows back through it to the original. A weight that you move this way is a result, and no longer the leaf that gets a `.grad`. `model.to(device)` takes care of this: it moves the numbers inside each parameter, and the parameter stays what it was.

## Afterwards

<details>
<summary>`x` has `requires_grad=True`, `y` does not. What about `x + y`, and what about `y * 2`?</summary>

`x + y` has it, because one of its inputs does. `y * 2` does not: nothing that it is made of needs a gradient.

</details>

<details>
<summary>You collect losses with `losses.append(loss)`, and the memory grows with every step. Why?</summary>

Each loss still has its history, with the intermediate results of its whole step. `loss.item()` or `loss.detach()` keeps only the number.

</details>

<details>
<summary>Does `x.detach()` copy the numbers of `x`?</summary>

No. Both share the memory, so writing into one changes the other. `x.detach().clone()` makes a copy.

</details>
