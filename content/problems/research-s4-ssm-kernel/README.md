---
name: research-s4-ssm-kernel
title: The same layer as one long filter
tags: [state-space-models, convolution, fourier]
difficulty: Advanced
---

## Statement

A layer with a state reads a text one step after the other:

$$h_t = a \odot h_{t-1} + b\, x_t \qquad\qquad y_t = \sum_n c_n\, h_{t,n}$$

For writing, that is ideal: a step costs next to nothing, and the state always has the same size. For training, it is terrible, since a graphics card would have to wait for each step. But the layer has no nonlinear function between its steps. So one can see through all of them, and the whole layer turns out to be a *convolution*: a filter as long as the text, that slides over it. And convolutions can be computed all at once.

$a$, $b$ and $c$ are $(N,)$, the state has $N$ numbers and begins with zeros.

- `by_steps(a, b, c, x)` computes the outputs one after the other, for `x` $(T,)$. Return $(T,)$.
- `kernel(a, b, c, T)` returns the filter $K$, $(T,)$. $K_j$ says how much an input that came $j$ steps ago adds to the output: $K_j = \sum_n c_n\, a_n^j\, b_n$.
- `by_filter(a, b, c, x)` computes the same outputs as `by_steps`, $y_t = \sum_{j=0}^{t} K_j\, x_{t-j}$, with the fast Fourier transform and without a loop over the text.

### Example

A state of two numbers, one that forgets quickly and one that forgets slowly. A single 1 comes in, and the output shows the filter.

```python
a, b, c = np.array([0.5, 0.9]), np.array([1.0, 1.0]), np.array([1.0, -1.0])
x = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 2.0])
print(by_steps(a, b, c, x).round(3))
print(kernel(a, b, c, 6).round(3))
print(by_filter(a, b, c, x).round(3))
```

```text output
[ 0.    -0.4   -0.56  -0.604 -0.594 -0.559]
[ 0.    -0.4   -0.56  -0.604 -0.594 -0.559]
[ 0.    -0.4   -0.56  -0.604 -0.594 -0.559]
```

### Rules

- The absolute value of every $a_n$ is at most 1. $T$ is at least 1.
- `by_filter` takes less than half a second for 200,000 inputs, with a state of 16 numbers.
- Both ways agree up to $10^{-6}$. What comes late must never change an earlier output.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: all powers at once</summary>

`a[:, None] ** np.arange(T)` is a table $(N, T)$ of all powers. A product with $c \odot b$ adds up its rows.

</details>

<details>
<summary>Hint 2: a product in place of a sliding sum</summary>

A convolution becomes a product of the two Fourier transforms, entry by entry. `np.fft.rfft` and `np.fft.irfft` do the transforms. The second one wants to be told the length of the result.

</details>

<details>
<summary>Hint 3: the end that comes back at the front</summary>

The Fourier transform sees both arrays as if they were repeated forever. So what runs out at the end comes in again at the beginning. If both are filled up with zeros to at least $2T$, there is room for it. `rfft` has an argument for that.

</details>

## Theory

### Seeing through the steps

Put the first equation into itself again and again. The state at time $t$ is

$$h_t = b\, x_t + a \odot b\, x_{t-1} + a^2 \odot b\, x_{t-2} + \dots$$

and the output is $\sum_j \left(\sum_n c_n a_n^j b_n\right) x_{t-j}$. The bracket does not depend on $t$ or on $x$. That is the filter.

This is only possible because the state is changed by multiplying and adding. With a tanh in between, as in an ordinary [recurrent network](seq-rnn-cell-forward), no such formula exists.

### Two ways, two uses

| | steps | filter |
| --- | --- | --- |
| work for $T$ inputs | $T \cdot N$, one after the other | $T N$ for the filter, $T \log T$ for the rest, all at once |
| good for | writing, where the next input is not known yet | training, where the whole text is there |

The same weights serve both. One trains with the filter, and then writes with the steps.

## Explanation

Without the zeros, the result has the right length, and all but the first outputs may even look right: a filter that has faded away by its end brings hardly anything around. The mistake shows only for slow filters. That is why the rules mention it.

$a_n$ close to 1 means a long memory, and $a_n = 0.5$ forgets half with every step. In S4, the numbers $a_n$ are complex, so the filter can also swing. The code stays the same, and one takes the real part at the end.

In [Mamba](research-mamba-selective-step), $a$ depends on the input. Then the filter is another one at every place, and the way over the Fourier transform is closed. It takes [another trick](research-mamba-ssm-scan) to compute it all at once.

## Afterwards

<details>
<summary>Why can a linear recurrent layer be computed as a convolution?</summary>

Without a nonlinear function between the steps, every output is a sum over all earlier inputs, with factors that depend only on how long ago they came. These factors are the filter.

</details>

<details>
<summary>Why are the arrays filled up with zeros before a convolution with the Fourier transform?</summary>

The transform treats them as repeated. Without room at the end, what runs out there is added to the beginning.

</details>
