---
name: research-mamba-selective-step
title: "Mamba: the input decides what is forgotten"
tags: [sequence-models, state-space, research-papers]
difficulty: Advanced
---

## Statement

A state of fixed size cannot hold a whole text. So a model has to choose which words to let in. In Mamba, each word brings its own [step size](research-mamba-zoh-discretize) $\Delta_t$. With a large step the old state fades and the word is taken in. With a tiny one the state stays, as if the word had not been there. The model learns to compute these steps from the words, and that is the "selective" in its name.

**The step size.** `selective_step(delta_raw)` turns any number, or an array of them, into a positive one, with the softplus:

$$\Delta = \log\left(1 + e^{\text{raw}}\right)$$

**The layer.** `selective_scan(x, delta_raw, A, B, C)` reads one channel with `T` numbers and carries `N` states:

$$h_t = \bar A_t \odot h_{t-1} + \bar B_t\, x_t \qquad y_t = \sum_n C_{tn}\, h_{tn}$$

| array | shape | |
|---|---|---|
| `x`, `delta_raw`, result | `(T,)` | input, raw step and output for each word |
| `A` | `(N,)` | negative, the same for all words |
| `B`, `C` | `(T, N)` | how strongly a word gets in, and what is read |

$\bar A_t$ and $\bar B_t$ come from `zoh_discretize(A, B, delta)`. `scan_by_doubling(a, u)` from [the scan](research-mamba-ssm-scan) computes $h_t = a_t h_{t-1} + u_t$ for arrays `(T, N)`. Both are there for you.

### Example

One state with $A = -1$, and $B = C = 1$. The numbers 5 and 7 come with a large step, the ones between them with a tiny one. The output holds the 5 until the 7 comes.

```python
x = np.array([5.0, 1.0, 2.0, 7.0, 3.0])
raw = np.array([20.0, -20.0, -20.0, 20.0, -20.0])
ones = np.ones((5, 1))
print(selective_scan(x, raw, np.array([-1.0]), ones, ones).round(3))
```

```text output
[5. 5. 5. 7. 7.]
```

### Rules

- `selective_step` is exact at both ends: about `raw` for 1000, and still larger than 0 for -100. Nothing overflows.
- Each word has its own step for all `N` states.
- No loop over the words.

### Hints

<details>
<summary>Hint 1: a softplus that survives</summary>

`np.exp(1000)` overflows. The formula is the logarithm of a sum of two exponentials, $e^0 + e^{\text{raw}}$. NumPy has a function with this name.

</details>

<details>
<summary>Hint 2: shapes that meet</summary>

The steps are `(T,)`, `A` is `(N,)` and `B` is `(T, N)`. Which shape do the steps need so that $\bar A$ comes out as `(T, N)`?

</details>

<details>
<summary>Hint 3: what the scan gets</summary>

The scan wants $u_t$, the whole new part of a step. It is $\bar B_t x_t$, and $x_t$ is one number for all `N` states.

</details>

## Explanation

The example shows the two ends. For a large step, $\bar A \approx 0$ and $\bar B \approx -B/A$: the state is replaced. For a tiny one, $\bar A \approx 1$ and $\bar B \approx 0$: it stays. The gates of an LSTM do the same with two extra functions. Here one number does both, because forgetting and taking in belong to the same time.

The softplus keeps the step positive. It is smooth, and for large inputs nearly the identity. A negative step would let time run backwards, and the state would grow.

Without the choice, with one $\Delta$ for all words, the layer is a convolution with a fixed, fading filter: how much a word counts depends only on how far back it is. With it, the filter depends on the text. Attention can choose as well, but it has to keep every word for that. Here, the state has the same size after 10 words and after 10 million.

In the real layer, $\Delta$, $B$ and $C$ come from linear layers on the word. There are 16 states for each channel, and all channels run side by side.

## Afterwards

<details>
<summary>What does "selective" mean in Mamba?</summary>

Step size, input and output weights are computed from each word. So the text itself decides which words change the state and which leave it as it is.

</details>

<details>
<summary>Which one number decides between keeping and replacing the state, and how?</summary>

The step size. For a large one, $e^{\Delta A}$ goes to 0 and the input replaces the state. For a tiny one, it is about 1 and nearly nothing comes in.

</details>

<details>
<summary>What does Mamba have to keep while it writes, compared with attention?</summary>

A state of fixed size. Attention keeps the keys and values of all words so far.

</details>
