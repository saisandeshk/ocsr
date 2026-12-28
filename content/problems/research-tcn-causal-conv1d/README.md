---
name: research-tcn-causal-conv1d
title: A convolution that never looks ahead
tags: [convolution, time-series]
difficulty: Intermediate
---

## Statement

A heart monitor should raise the alarm now, not in a minute. So a network for such signals may use only what has come so far. A usual convolution looks to both sides. A *causal* one uses the present value and those before it:

$$\text{out}_t = \sum_{j=0}^{K-1} w_j \, x_{t - d \cdot j}$$

Values before the beginning count as 0. The number $d$ is the *dilation*: with $d = 1$, the kernel sees neighbors, with $d = 4$ every fourth value. That is how a small kernel looks far back.

Write

- `causal_conv(x, w, dilation=1)`: `x` has the shape $(N, T)$, $N$ signals with $T$ values, and `w` has the shape $(K,)$. The result has the shape $(N, T)$.
- `reach(kernel, dilations)`: for a stack of such layers, all with the kernel length `kernel` and with these dilations, how many values of the input have an influence on one value of the output.

### Example

An impulse goes through three layers with the dilations 1, 2 and 4. It is felt for eight steps, and never before it comes.

```python
x = np.zeros((1, 12))
x[0, 2] = 1.0
for d in (1, 2, 4):
    x = causal_conv(x, np.array([1.0, 1.0]), d)
print(x[0].astype(int), reach(2, [1, 2, 4]))
```

```text output
[0 0 1 1 1 1 1 1 1 1 0 0] 8
```

### Rules

- `w[0]` belongs to the present value, `w[1]` to the one that lies `dilation` steps back, and so on.
- The kernel may reach back beyond the beginning, even for all $T$ values.
- A loop over the kernel is fine, one over the time is not. `x` is not changed.

### Hints

<details>
<summary>Hint 1: one weight at a time</summary>

What does a single weight $w_j$ contribute? The whole signal, multiplied by $w_j$ and moved to the right by $d \cdot j$ places.

</details>

<details>
<summary>Hint 2: a layer adds to the reach</summary>

The first layer sees $1 + (K-1) d_1$ values. How much further back does the second one look, starting from the first value that the layer below still sees?

</details>

## Theory

### Far back with few layers

A layer with the dilation $d$ adds $(K - 1)\,d$ values to the reach:

$$R = 1 + (K - 1) \sum_l d_l$$

With the dilation 1 everywhere, 100 layers with $K = 2$ see 101 values. If the dilation doubles from layer to layer, 1, 2, 4, …, then 10 layers see $1 + 1023 = 1024$. The reach grows exponentially with the depth, and no value in between is left out: the example shows it, since the impulse has the same influence in all eight steps.

### Causal by padding

A framework has only the usual convolution. One adds $(K-1)\,d$ zeros at the *left* end of the signal, none at the right, and then convolves without any other padding. The output has the length of the input, and each value sees only the past.

## Explanation

The loop runs over the weights, which are few, and each step works on whole signals. The part of the signal that would fall out at the right end is cut off with `x[:, : T - shift]`.

A causal network needs the same work for each new value, and all values of a training signal can be computed at once. A [recurrent cell](seq-rnn-cell-forward) has to go step by step. On the other hand, the recurrent cell can remember without an end, and the convolution forgets everything beyond its reach.

To test whether a network is causal, change one input and look at which outputs move. If one moves *before* the change, there is a leak. That test takes three lines and finds a wrong padding at once.

## Afterwards

<details>
<summary>What makes a convolution causal?</summary>

Each output uses only the present and earlier inputs. In practice, all the padding goes to the left end.

</details>

<details>
<summary>Why do the dilations double from layer to layer?</summary>

Then the reach grows exponentially with the number of layers, and no input in between is left out. Ten layers with a kernel of 2 see 1,024 values.

</details>
