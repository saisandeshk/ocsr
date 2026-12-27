---
name: dl-activation-selu
title: "SELU: numbers that keep their size by themselves"
tags: [deep-learning, activations]
difficulty: Intermediate
---

## Statement

In a deep network the numbers tend to grow or shrink from layer to layer. After fifty layers they are huge, or gone. Most networks put a normalization between the layers. SELU does without: its two constants are chosen so that numbers with mean 0 and variance 1 come out with mean 0 and variance 1 again. It works only together with weights of the right size, so you write both.

**The activation.** `selu(x)` returns, element by element,

$$y = \lambda \begin{cases} x & x > 0 \\ \alpha\,(e^{x} - 1) & x \le 0 \end{cases}$$

$$\lambda = 1.0507009873554805 \qquad \alpha = 1.6732632423543772$$

**The weights.** `selu_weights(rng, fan_in, fan_out)` returns an array of shape `(fan_in, fan_out)`, drawn from a normal distribution with mean 0. A layer computes `x @ W`, so each output is a sum over `fan_in` inputs. Choose the variance of the weights so that this sum has variance 1 when the inputs have mean 0 and variance 1.

### Example

Thirty layers later, the mean is still about 0 and the standard deviation about 1.

```python
print(selu(np.array([-100.0, -1.0, 0.0, 1.0])).round(4))

rng = np.random.default_rng(1)
x = rng.normal(size=(100, 300))
for _ in range(30):
    x = selu(x @ selu_weights(rng, 300, 300))
print(f"{x.mean():.1f} {x.std():.1f}")
```

```text output
[-1.7581 -1.1113  0.      1.0507]
0.0 1.0
```

### Rules

- Use all the digits of the two constants.
- `rng` is a NumPy generator, and all the weights come from `rng.normal`.
- Nothing overflows for large inputs, and `x` stays as it was. You solved this for [ELU](dl-activation-elu).

### Hints

<details>
<summary>Hint 1: an old acquaintance</summary>

Compare the formula with the one of ELU. What is left to do once you have that?

</details>

<details>
<summary>Hint 2: the variance of a sum</summary>

One output is $w_1 x_1 + \dots + w_n x_n$ with $n$ = `fan_in`. For independent numbers with mean 0, the variance of a product is the product of the variances, and the variance of a sum is the sum of the variances. What is it here?

</details>

<details>
<summary>Hint 3: variance and scale</summary>

`rng.normal` takes a `scale`, which is the standard deviation and not the variance. The third argument is the shape.

</details>

## Theory

### Where the two constants come from

If the sum in front of the activation has many terms, it is close to a standard normal variable $Z$. Ask for mean 0 behind it:

$$\mathbb{E}[\operatorname{selu}(Z)] = \lambda \left( \frac{1}{\sqrt{2\pi}} + \alpha \left( e^{1/2}\, \Phi(-1) - \frac{1}{2} \right) \right) = 0$$

The first term comes from the right side and the second from the left, and $\Phi$ is the distribution function of $Z$. Only $\alpha$ can make this 0, and it has to be $0.3989 / 0.2384 = 1.6733$. Then $\lambda$ is chosen so that $\mathbb{E}[\operatorname{selu}(Z)^2] = 1$.

### Why small deviations do not add up

Suppose the variance has become too small. Then most numbers are close to 0, where the slopes are $\lambda = 1.05$ on the right and $\lambda \alpha = 1.76$ on the left. Both are larger than 1, so the variance grows. Suppose it has become too large. Then the left side lies flat near its floor, and only the right half contributes: about $\lambda^2 / 2 = 0.55$ of the variance is left. From both sides the numbers are led back to 1.

## Explanation

The activation is ELU with a factor in front. The weights have variance `1 / fan_in`, so their standard deviation is the square root of that.

Leave out one of the parts and the balance is gone. With these weights and ReLU, half of the second moment is lost in each layer, and after thirty layers a billionth is left. With SELU and weights of variance 1, the first layer returns numbers with a variance of `fan_in`.

In PyTorch, `torch.nn.SELU` is the activation, and `kaiming_normal_` with `nonlinearity="linear"` gives these weights. Ordinary dropout sets numbers to 0 and shifts mean and variance, so SELU has its own form of it, `AlphaDropout`. Convolutional networks and transformers with residual connections stayed with normalization layers, which do not ask for any of this.

## Afterwards

<details>
<summary>A layer has `fan_in` inputs with variance 1. Which variance must its weights have for outputs of variance 1?</summary>

`1 / fan_in`, because the output is a sum of `fan_in` products, and their variances add up.

</details>

<details>
<summary>Why does ReLU need weights with twice that variance?</summary>

ReLU sets half of the numbers to 0, and with them half of the second moment is lost. The factor 2 makes up for it.

</details>

<details>
<summary>What does SELU need besides the function itself?</summary>

Weights with mean 0 and variance `1 / fan_in`, and inputs that are standardized. Then mean 0 and variance 1 are kept from layer to layer.

</details>
