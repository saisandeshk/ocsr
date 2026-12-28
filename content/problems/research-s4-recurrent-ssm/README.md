---
name: research-s4-recurrent-ssm
title: Eight numbers that remember a whole curve
tags: [state-space-models, linear-algebra, papers]
difficulty: Advanced
---

## Statement

A signal comes in, one value after the other: a voice, a temperature, a pulse. You may keep eight numbers. After a thousand values, can you still say what the *whole* signal looked like, from its beginning? With the right rule for changing the eight numbers, you can. This rule, called HiPPO, is where state space models such as S4 and Mamba come from.

The state $x$ has $N$ numbers and begins with zeros. When value number $k$ comes in ($k = 1, 2, \dots$), the new state solves

$$x_{\text{new}} = x_{\text{old}} + \frac1k \left( A\, x_{\text{new}} + B\, u_k \right)$$

The new state stands on both sides, so there is a system of equations to solve in every step. The matrix $A$ and the vector $B$ are fixed, for rows $n$ and columns $m$ counted from 0:

$$A_{nm} = \begin{cases} -\sqrt{(2n + 1)(2m + 1)} & n > m \\ -(n + 1) & n = m \\ 0 & n < m \end{cases} \qquad\qquad B_n = \sqrt{2n + 1}$$

- `hippo(N)` returns the pair $(A, B)$, with the shapes $(N, N)$ and $(N,)$.
- `remember(signal, N)` goes through all values of the signal, $(T,)$, and returns the state at the end, $(N,)$.
- `recall(state, T)` draws the signal again, $(T,)$, from the state alone. Value $k$ (from 0) lies at the place $s = 2\,\frac{k + 0.5}{T} - 1$, between $-1$ and 1, and is

$$\sum_{n} x_n\, \sqrt{2n + 1}\; P_n(s)$$

  with the *Legendre polynomials* $P_n$. `legendre(s, N)` is there for you and returns their values, $(T, N)$, with a column for each $n$.

### Example

A thousand values of a wave with a trend, kept in 2, 4 and 8 numbers. In the last line, four values of the signal, and what eight numbers remember of them.

```python
t = np.linspace(0, 1, 1000)
signal = np.sin(6 * t) + 0.5 * t
for N in (2, 4, 8):
    again = recall(remember(signal, N), 1000)
    print(N, "numbers, error", np.sqrt(np.mean((again - signal) ** 2)).round(4))
print(signal[[0, 250, 500, 999]].round(2), again[[0, 250, 500, 999]].round(2))
```

```text output
2 numbers, error 0.4143
4 numbers, error 0.0593
8 numbers, error 0.0032
[0.   1.12 0.39 0.22] [-0.    1.12  0.39  0.22]
```

### Rules

- The state is exact up to rounding, so a step that puts the *old* state into the bracket is not good enough.
- A signal has at least one value. `remember` works for a signal of any length without being told the length beforehand.
- `signal` is not changed.

### Hints

<details>
<summary>Hint 1: all unknowns on one side</summary>

Bring $\frac1k A\, x_{\text{new}}$ to the left. What does the matrix in front of $x_{\text{new}}$ look like then? `np.linalg.solve` does the rest.

</details>

<details>
<summary>Hint 2: A without loops</summary>

With $r_n = \sqrt{2n + 1}$, the lower part of $A$ is the outer product of $r$ with itself. `np.tril` with `-1` keeps what is strictly below the diagonal.

</details>

## Theory

### What the numbers mean

Any reasonable curve on the interval from $-1$ to 1 can be written as a sum of Legendre polynomials: a constant, a straight line, a parabola and so on. The more of them, the finer. The state holds the weight of each, for the *whole* signal up to now.

When a new value comes in, the past has to shrink a little: what was the whole interval is now a bit less than the whole. All weights change by that, and it turns out that they change by a fixed matrix, divided by the time. This matrix is $A$. The term $B u$ puts the new value in at the right end.

That is the surprising part: nobody has to keep the signal to update its description.

### From here to language models

A recurrent network with a random matrix forgets, as [its gradients](seq-rnn-bptt-vanishing-exploding) show. With this matrix, it remembers by design. When S4 took HiPPO as the start for a matrix that is then learned, it solved tasks with 16,000 steps in which no other recurrent network was better than chance.

## Explanation

The step solves for the new state instead of using the old one on the right. This is the *implicit Euler method*. The entries of $A$ are large, and with the old state on the right, the first steps would jump far beyond the goal.

A signal with a sharp jump needs many polynomials, like any sharp edge. Eight numbers draw a smooth curve through it.

$P_n$ and the factors $\sqrt{2n + 1}$ come from the [orthogonality](math-gram-schmidt) of these polynomials. That is why one weight can be computed without knowing the others.

S4 makes the matrix [diagonal](research-s4-ssm-kernel) afterwards, so that a step costs $N$ operations and not $N^3$.

## Afterwards

<details>
<summary>What does the state of HiPPO describe?</summary>

The whole signal so far, as weights of Legendre polynomials: a constant, a line, a parabola and so on. With each new value, all weights are adapted.

</details>

<details>
<summary>What is implicit about the implicit Euler method?</summary>

The new state stands on both sides of the equation, so one has to solve for it. In return, the step is stable even if the matrix has large entries.

</details>
