---
name: math-partial-derivatives
title: Turn one knob, hold the others
tags: [math, calculus, gradient]
difficulty: Beginner
---

## Statement

How long is the way until a car stands still? It depends on the speed, on the time until the driver reacts, and on the grip of the road. To see how much each of them matters, change *one* a little and hold the others. What the result does per unit of the change is the *partial derivative*,

$$\frac{\partial f}{\partial x_i} \approx \frac{f(\dots, x_i + \varepsilon, \dots) - f(\dots, x_i - \varepsilon, \dots)}{2\, \varepsilon}$$

All of them together are the *gradient*, a list with one slope for each input. Training a network needs it, with one slope for each weight.

Write two functions. `f` takes an array $(N,)$ and returns a number, and `x` is $(N,)$.

`partial_derivative(f, x, index, eps=1e-5)` returns the slope along the input `index`, as a `float`.

`gradient(f, x, eps=1e-5)` returns all $N$ slopes, $(N,)$.

### Example

At 20 meters per second, with 1 second to react and a dry road. One more meter per second costs 3.9 meters. One more second costs 20. More grip makes the way shorter, so its slope is negative.

```python
def way(x):
    speed, reaction, grip = x
    return speed * reaction + speed**2 / (2 * grip * 9.81)

x = np.array([20.0, 1.0, 0.7])
print(round(way(x), 1))
print(gradient(way, x).round(1))
```

```text output
49.1
[  3.9  20.  -41.6]
```

### Rules

- Use the formula above, with a step to both sides. The tests allow a relative error of `1e-6`.
- `x` may hold whole numbers, and is not changed.
- `f` is called with an array $(N,)$ in which all other inputs are exactly those of `x`.

### Hints

<details>
<summary>Hint 1: two neighbors</summary>

You need two copies of `x` that differ from it in one place. What happens to a step of 0.00001 if the array holds whole numbers?

</details>

<details>
<summary>Hint 2: all of them</summary>

You have a function for one slope. For which `index` do you call it?

</details>

## Theory

### What the slopes say together

Change all inputs a little, one after the other. The first one changes $f$ by about $\frac{\partial f}{\partial x_1} h_1$. Then the second one, starting from a point that is a little further on. For a smooth function the slope there is nearly the same, so it adds about $\frac{\partial f}{\partial x_2} h_2$, and so on:

$$f(x + h) \approx f(x) + \sum_i \frac{\partial f}{\partial x_i}\, h_i$$

So $N$ numbers describe what *any* small change does. In the example, 1 meter per second less and a road with 0.1 more grip save about $3.9 + 4.2 = 8.1$ meters. The true number is 7.1, since the steps are not so small.

## Explanation

A slope has a unit: meters per second of reaction, meters per unit of grip. The number 20 is thus not "more important" than 3.9. It becomes so only with the range in which an input can change. Nobody reacts a full second faster, but everybody can drive 3 meters per second slower. For the same reason, gradient descent has trouble with inputs of very different size, and one [scales them first](math-feature-scaling).

An array of whole numbers cuts the step off: `x[0] += 1e-5` leaves 20 at 20, or raises an error. `np.array(x, float)` makes a copy with room for it.

The step to both sides makes an error of the order $\varepsilon^2$ instead of $\varepsilon$, as with [functions of one number](math-derivatives-first-principles).

This way calls $f$ $2N$ times. For a network with a billion weights that is hopeless. Backpropagation gives all slopes for the price of a few calls. The slow way remains as [the test](dl-core-numerical-gradient-checking) of whether somebody has done it right.

## Afterwards

<details>
<summary>What is a partial derivative?</summary>

The slope of a function along one input while all other inputs stay as they are.

</details>

<details>
<summary>You know the gradient. How much does $f$ change if all inputs change a little?</summary>

By about the sum of slope times change over all inputs.

</details>

<details>
<summary>Why does nobody train networks with differences like these?</summary>

They need two calls of the loss for every weight. Backpropagation gives all slopes in one pass back.

</details>
