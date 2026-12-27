---
name: research-mamba-zoh-discretize
title: "Mamba: from a flow to a step"
tags: [sequence-models, state-space, research-papers]
difficulty: Advanced
---

## Statement

Mamba reads a text without attention. It carries a small state from word to word, and this state follows a law from physics: like the heat of a cup of tea, it fades on its own, and what comes in warms it up.

$$\frac{dh}{dt} = A\,h + B\,x$$

With $A < 0$ the state $h$ decays, and $B$ says how strongly the input $x$ gets in. A text has no continuous time, so each word is held for a while $\Delta$. What the flow does in this time can be computed exactly, in a single step:

$$h_{\text{new}} = \bar A\, h + \bar B\, x \qquad\qquad \bar A = e^{\Delta A} \qquad \bar B = \frac{e^{\Delta A} - 1}{A}\, B$$

Write `zoh_discretize(A, B, delta)`. It returns `(A_bar, B_bar)`. The three arguments are numbers, or arrays that broadcast with each other. Then every element is a state of its own.

### Example

A state that decays with $A = -1$ and takes in an input of 1. The longer the input is held, the less is left of the old state, and the closer the new part gets to 1.

```python
A_bar, B_bar = zoh_discretize(-1.0, 1.0, np.array([0.1, 1.0, 10.0]))
print(A_bar.round(3))
print(B_bar.round(3))
```

```text output
[0.905 0.368 0.   ]
[0.095 0.632 1.   ]
```

### Rules

- $A = 0$ is allowed: nothing decays, and $\bar B = \Delta B$. No warning appears, even if only some elements are 0.
- The result is exact for tiny steps too. For $\Delta = 10^{-12}$, at least nine digits of $\bar B$ are right.
- Numbers give numbers, arrays give arrays.

### Hints

<details>
<summary>Hint 1: a difference of nearly equal numbers</summary>

What is `np.exp(1e-12) - 1`, and what should it be? NumPy has a function that computes $e^z - 1$ without the detour over a number near 1.

</details>

<details>
<summary>Hint 2: a function of one number</summary>

Write $\bar B$ with $z = \Delta A$, so that it reads $\varphi(z) \cdot \Delta B$. What is $\varphi$, and where does it go for $z \to 0$?

</details>

<details>
<summary>Hint 3: only some elements are zero</summary>

`np.where` computes both of its branches everywhere, so a division by 0 still happens in the one that is thrown away. Put a harmless number in place of the zeros before you divide.

</details>

## Theory

### Where the two formulas come from

Without input, $dh/dt = A h$ has the solution $h(t) = e^{tA} h(0)$. That is $\bar A$. With a constant input there is a level at which nothing changes any more: $A h^* + B x = 0$, so $h^* = -Bx/A$. The distance to this level decays like everything else:

$$h(\Delta) - h^* = e^{\Delta A}\,(h(0) - h^*)$$

Solve for $h(\Delta)$, and the factor of $x$ is $(e^{\Delta A} - 1) B / A$. Holding the input constant during the step is called a zero-order hold, and that is where the name of the function comes from.

## Explanation

With $z = \Delta A$ the gain is $\varphi(z) \, \Delta B$, where $\varphi(z) = (e^z - 1)/z$. This function has a hole at 0, and its value there is 1. Two things go wrong if you type in the formula as it stands. At $A = 0$ it divides 0 by 0. And near it, $e^z - 1$ loses its digits: for $z = 10^{-12}$ only about four are left, because the 1 takes up the others. `np.expm1` does not have this problem.

In Mamba there are 16 such states for each channel, and $\Delta$ is different for each word. The formula for $\bar A$ is used as it is. For $\bar B$, Mamba's program takes the simpler $\Delta B$, which is the limit for small steps. That changes little, because what matters most is how fast the state fades.

## Afterwards

<details>
<summary>What do a large and a small step do to the state?</summary>

A large step forgets the old state and takes the new input in. A small one leaves the state nearly as it was.

</details>

<details>
<summary>Why `np.expm1(z)` and not `np.exp(z) - 1`?</summary>

For small `z`, the exponential is a number near 1, and most digits of the difference are lost. `expm1` computes the difference directly.

</details>
