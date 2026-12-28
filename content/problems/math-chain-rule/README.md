---
name: math-chain-rule
title: The slope of a whole chain
tags: [math, derivatives, chain-rule]
difficulty: Beginner
---

## Statement

Turn the input a little, and the output moves a little. The slope says by how much more. If several functions stand in a row, each one passes the movement on and makes it larger or smaller by its own slope. So the slopes multiply. This is the *chain rule*, and training a neural network rests on it. For two functions it reads

$$\big(f(g(x))\big)' = f'(g(x)) \cdot g'(x)$$

Look at where $f'$ is evaluated: not at $x$, but at what reaches $f$.

Write `chain(steps, x)` for any number of functions. `steps` is a list of pairs `(f, df)`: a function of one number and its derivative. The first pair is applied first. Return the pair `(value, slope)`: what comes out at the end, and the derivative of the whole chain at `x`.

### Example

First squaring and adding 1, then times 3. At 2, the first function gives 5 with a slope of 4, and the second one 15 with a slope of 3. In the other order, both the value and the slope are different.

```python
square = (lambda x: x * x + 1, lambda x: 2 * x)
triple = (lambda x: 3 * x, lambda x: 3)
print(chain([square, triple], 2))
print(chain([triple, square], 2))
```

```text output
(15, 12)
(37, 36)
```

### Rules

- A chain without any function gives back `x`, with the slope 1.
- Each function and each derivative is called exactly once.

### Hints

<details>
<summary>Hint 1: carry two numbers along</summary>

Go through the list from the front. Which value goes into the function that is next? What do you do to the slope that you have so far?

</details>

<details>
<summary>Hint 2: the order of two lines</summary>

Both `f` and `df` of a pair get the same input. Which of the two variables may you therefore overwrite last?

</details>

## Theory

### Why slopes multiply

Close to one point, a smooth function is nearly a straight line. A small step $h$ of the input moves $g$ by about $g'(x) \cdot h$. This is the step that $f$ sees, and it starts at $g(x)$. So $f$ moves by about

$$f'(g(x)) \cdot g'(x) \cdot h$$

Divided by $h$, that is the slope of the whole. With more functions, each one adds its factor, taken at the value that arrives there.

### A long product is seldom of moderate size

With 50 steps that each have a slope of 0.8, the whole has $0.8^{50}$, which is $0.00001$. With 1.2 it is 9,100. In a deep network, the first case means that the early layers hardly learn, and the second that the training blows up.

## Explanation

The value and the slope walk through the chain side by side. Computing `f(x)` again from the start for each derivative would give the same numbers, with a number of calls that grows with the square of the length.

Two mistakes are common: evaluating every derivative at the original `x`, and evaluating it at the value *after* its function. A straight line has the same slope everywhere, so a test with lines finds neither.

This way from the front to the back is called *forward mode*. It gives the derivative by one input in a single walk. A network has millions of inputs in this sense, its weights, and one output, the loss. For that, one multiplies the same slopes from the back to the front, in *reverse mode*, and gets the derivatives by all weights in one walk. That is backpropagation, and [a small engine for it](dl-core-minimal-autograd-engine) is a problem of its own.

## Afterwards

<details>
<summary>In the derivative of $f(g(x))$, at which point is $f'$ evaluated?</summary>

At $g(x)$, the value that arrives at $f$. Not at $x$.

</details>

<details>
<summary>What happens to the slope of a long chain whose functions each have a slope of 0.8?</summary>

It shrinks by this factor at each step, and after 50 steps it is about 0.00001.

</details>

<details>
<summary>Why does backpropagation multiply the slopes from the back to the front?</summary>

There is one output, the loss, and a great number of weights. From the back, one walk gives the derivatives by all of them.

</details>
