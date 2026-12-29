---
name: ode-stability
title: Will it stay there or fall over? (stability from two eigenvalues)
tags: [differential equations, eigenvalues, numerics]
difficulty: Intermediate
---

## Statement

A pendulum can stand still in two positions: hanging down, and standing on its head. Nobody has ever seen the second one last. For a pendulum this is no surprise, but the same question decides whether a bridge, a power grid or a stock of fish returns to its balance after a push. The answer is in four numbers, the slopes at the point of rest.

A system is a function `f` that takes $x$ and $y$ and returns the pair $(x', y')$. At a *point of rest* both are 0. Write three functions.

- `slopes(f, x, y)` returns the Jacobian matrix at this point, as `((a, b), (c, d))`: how fast $x'$ changes with $x$ and with $y$, then the same for $y'$. Use differences to both sides, for example $\frac{f(x + h, y) - f(x - h, y)}{2h}$ with $h = 10^{-5}$.
- `rest(f, x, y)` returns the point of rest near $(x, y)$, by Newton's method.
- `verdict(f, x, y)` says what happens near a point of rest: `"stable"` if every small push dies out, `"unstable"` if every small push grows, `"saddle"` if it depends on the direction. If the state goes around the point on the way, the word `" spiral"` is added: `"stable spiral"` or `"unstable spiral"`.

### Example

A pendulum with friction: $x$ is the angle, $y$ the speed. Then the system $x' = x(3 - x - 2y)$, $y' = y(2 - x - y)$, two kinds of animals that eat the same food.

```python
from math import sin
pendulum = lambda x, y: (y, -sin(x) - 0.2 * y)
print(verdict(pendulum, 0, 0), "|", verdict(pendulum, 3.141592653589793, 0))
rivals = lambda x, y: (x * (3 - x - 2 * y), y * (2 - x - y))
for guess in [(0.1, 0.1), (3.1, 0.1), (0.1, 1.9), (0.9, 1.2)]:
    x, y = rest(rivals, *guess)
    print(f"({x:.4f}, {y:.4f})", verdict(rivals, x, y))
```

```text output
stable spiral | saddle
(0.0000, 0.0000) unstable
(3.0000, 0.0000) stable
(0.0000, 2.0000) stable
(1.0000, 1.0000) saddle
```

### Rules

- The functions are smooth. `slopes` is compared with a tolerance of $10^{-6}$, `rest` with $10^{-9}$.
- `rest` gets a guess that is close enough for Newton's method. Ten rounds are enough.
- In the tests of `verdict`, no eigenvalue has the real part 0, and the two eigenvalues are never equal. So there is no case between two answers.

### Hints

<details>
<summary>Hint 1: Newton's method for two equations</summary>

Near $(x, y)$ the system is almost linear. Which step $(u, v)$ makes $f + J \cdot (u, v)$ equal to 0? That is a linear system with two unknowns.

</details>

<details>
<summary>Hint 2: the two eigenvalues</summary>

For a matrix with two rows they are the solutions of $\lambda^2 - (a + d)\lambda + (ad - bc) = 0$. What does a solution $e^{\lambda t}$ do if $\lambda$ is negative, positive, or has an imaginary part?

</details>

## Theory

### Near the point, only the slopes matter

Let $(x_0, y_0)$ be the point of rest and $(u, v)$ the distance from it. As long as $u$ and $v$ are small, Taylor's formula gives

$$\begin{pmatrix} u' \\ v' \end{pmatrix} \approx J \begin{pmatrix} u \\ v \end{pmatrix}, \qquad J = \begin{pmatrix} a & b \\ c & d \end{pmatrix}$$

because $f$ itself is 0 there. If $w$ is an eigenvector of $J$ with $Jw = \lambda w$, then $e^{\lambda t} w$ is a solution of this linear system, and all solutions are sums of two of these. With $\lambda = \alpha + i\beta$, the size is $e^{\alpha t}$, and $\beta$ makes it turn. So:

- both real parts negative: every push dies out;
- both positive: every push grows;
- one of each: along one direction it dies out, along the other it grows. This is a saddle, and in practice it is unstable, since a push never has exactly the good direction.

The theorem of Hartman and Grobman says that the original system behaves in the same way near the point, as long as no real part is 0.

### Reading it off without the eigenvalues

The sum of the eigenvalues is the trace $\tau = a + d$, and their product the determinant $\Delta = ad - bc$. A negative product means one positive and one negative eigenvalue: a saddle. Otherwise the sign of $\tau$ decides. They are not real if $\tau^2 < 4\Delta$, and then the state runs in spirals.

## Explanation

For the hanging pendulum, $J = \begin{pmatrix} 0 & 1 \\ -1 & -0.2 \end{pmatrix}$, with the trace $-0.2$ and the determinant 1: a stable spiral, which is the swinging that slowly dies out. At the top, $\sin x$ has the slope $-1$, the determinant becomes $-1$, and there is the saddle.

The rivals show what the method is good for. There is a balance with both kinds alive, at $(1, 1)$, but it is a saddle: any small advantage grows, and one kind dies out. The two points with a single kind are stable. Which of them is reached depends on the start.

Without friction the pendulum has the real part 0. Then the linear system cannot decide, and one needs another argument, such as a quantity that is conserved.

A difference to both sides has an error of the order $h^2$, and one to a single side of the order $h$. With $h = 10^{-5}$ one gets about ten digits. A much smaller $h$ would be worse, because of rounding.

## Afterwards

<details>
<summary>When is a point of rest stable?</summary>

If all eigenvalues of the matrix of slopes have a negative real part.

</details>

<details>
<summary>What is a saddle?</summary>

A point of rest with one positive and one negative eigenvalue. Along one direction the state comes closer, along the other it leaves.

</details>

<details>
<summary>What do the trace and the determinant say about two eigenvalues?</summary>

They are their sum and their product.

</details>
