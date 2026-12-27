---
name: dl-training-sequential-container
title: Forward in order, backward in reverse
tags: [deep-learning, layers, software]
difficulty: Beginner
---

## Statement

Every layer knows two things: how to get from its input to its output, and how to get from the gradient for its output to the one for its input. A container that puts layers in a row needs nothing more to train a whole network. It is backpropagation, written as two loops.

Write the class `Sequential`, a [module](dl-training-module-base-class) made of other modules.

- `Sequential(*layers)` takes any number of layers, keeps them in the list `self.layers`, and registers each as a child under its number: `"0"`, `"1"`, and so on.
- `forward(x)` passes `x` through all of them, and returns the last output.
- `backward(grad_output)` passes the gradient back through all of them, and returns the gradient for `x`.

```text
          ┌─────────┐      ┌─────────┐      ┌─────────┐
x ──────▶ │ layer 0 │ ───▶ │ layer 1 │ ───▶ │ layer 2 │ ───▶ y
grad_x ◀─ │         │ ◀─── │         │ ◀─── │         │ ◀─── grad_output
          └─────────┘      └─────────┘      └─────────┘
```

Each layer has `forward(x)` and `backward(grad_output)`, and remembers by itself what it needs from its forward pass.

### Example

First times 2, then squared: $y = (2x)^2$. For $x = 3$ that is 36, with the slope $8x = 24$.

```python
class Double(Module):
    def forward(self, x):
        return 2 * x

    def backward(self, grad_output):
        return 2 * grad_output

class Square(Module):
    def forward(self, x):
        self.x = x
        return x**2

    def backward(self, grad_output):
        return 2 * self.x * grad_output

model = Sequential(Double(), Square())
print(model.forward(3), model.backward(1))
```

```text output
36 24
```

### Rules

- `Module` comes with the starter. Use `register_module`, so that `parameters()` finds the parameters of all the layers.
- Without any layers, `forward` and `backward` return what they get.
- A `Sequential` can be a layer of another one.

### Hints

<details>
<summary>Hint 1: one name for what travels</summary>

After the first layer nobody needs `x` any more. What could the next layer be given in its place?

</details>

<details>
<summary>Hint 2: who is asked first</summary>

`grad_output` is the gradient for the output of which layer? What does that layer return, and who needs it?

</details>

<details>
<summary>Hint 3: the constructor</summary>

`Module` has a constructor that has to run before anything can be registered. Then go through the layers together with their numbers. `enumerate` gives you both.

</details>

## Theory

### The chain rule as a loop

Three layers in a row compute $y = f_2(f_1(f_0(x)))$. By the chain rule the slope is a product, with one factor for each layer:

$$\frac{\partial L}{\partial x} = \frac{\partial L}{\partial y} \cdot f_2' \cdot f_1' \cdot f_0'$$

Read from left to right, this is the loop of `backward`. It starts with the gradient for the last output, and each layer multiplies its own factor to it. A layer needs neither the formula of the others nor their number.

## Explanation

Each loop overwrites its own variable: the output of one layer is the input of the next. Handing the original `x` to every layer is the common slip, and leaves only the effect of the last one.

`Sequential` is a module itself, with the same `forward` and `backward`. So it can stand wherever a layer can, and blocks can be put together from blocks.

`torch.nn.Sequential` has no `backward`. While `forward` runs, autograd writes down which operations were used, and walks that record in reverse. This also covers networks that are not a row, with branches and sums.

## Afterwards

<details>
<summary>What does a layer have to offer so that a container can train a row of them?</summary>

A forward pass, and a backward pass that turns the gradient for its output into the one for its input. It also has to remember what the backward pass needs.

</details>

<details>
<summary>In which order does the gradient go through the layers, and why?</summary>

From the last to the first. A layer needs the gradient for its own output, and that is what the layer after it returns.

</details>
