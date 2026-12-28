---
name: dl-losses-mixture-density-network
title: Two right answers, and the mean of them is wrong (mixture density networks)
tags: [deep-learning, loss, probability]
difficulty: Advanced
---

## Statement

A robot arm can reach a cup with its elbow up or with its elbow down. A network that is trained on both with the squared error learns the mean of the two, and with this angle the hand misses the cup. The error is not in the network but in the question: it asks for one number where there are two.

A *mixture density network* answers with a whole distribution, a sum of $K$ bell curves:

$$p(y) = \sum_{k} \pi_k\, \frac{1}{\sigma_k \sqrt{2\pi}} \exp\!\left( -\frac{(y - \mu_k)^2}{2 \sigma_k^2} \right)$$

For each example, the last layer gives $3K$ numbers, in this order: $K$ scores, $K$ centers $\mu_k$, and $K$ logarithms of widths, $\ln \sigma_k$. The shares $\pi$ are the softmax of the scores, and $\sigma_k = e^{\ln \sigma_k}$ is above 0 without any further care.

- `mdn_loss(raw, y)` gets the output of the last layer, `raw` of the shape $(N, 3K)$, and the true values `y`, $(N,)$. It returns the mean of $-\ln p(y_n)$ over the examples, as a `float`.
- `mixture_mean(raw)` returns the mean of each mixture, $\sum_k \pi_k \mu_k$, $(N,)$. This is what a network with the squared error would say.

### Example

For the same input, the true angle is about $-2$ in half of the cases and about $+2$ in the other half. The best single bell stands in the middle. Two bells, each with a width of 0.1, describe what happens.

```python
rng = np.random.default_rng(0)
y = rng.choice([-2.0, 2.0], size=1000) + 0.1 * rng.normal(size=1000)
one = np.array([[0.0, 0.0, np.log(2.0)]])
two = np.array([[0.0, 0.0, -2.0, 2.0, np.log(0.1), np.log(0.1)]])
for raw in (one, two):
    print(mixture_mean(raw), round(mdn_loss(np.repeat(raw, 1000, axis=0), y), 3))
print("the mean itself:", round(mdn_loss(two, np.array([0.0])), 1))
```

```text output
[0.] 2.116
[0.] -0.213
the mean itself: 198.6
```

The last line is the loss of the value 0 under the two bells. The mean of all answers is itself no answer.

### Rules

- All logarithms are natural ones. The loss may be negative: a density can be above 1.
- A value that lies thousands of widths away from every center has a density that rounds to 0. The loss is still exact, and finite. Scores may be large as well.
- No loop over the examples or over the bells. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: three parts of one row</summary>

`np.split(raw, 3, axis=1)` cuts the columns into three equal parts. `y` needs a second axis to be compared with $K$ centers.

</details>

<details>
<summary>Hint 2: never leave the logarithms</summary>

Write down $\ln \pi_k$ and the logarithm of bell $k$ at $y$. Their sum is the logarithm of one summand of $p(y)$. How do you get the logarithm of a sum from the logarithms of the summands, without computing any of them?

</details>

<details>
<summary>Hint 3: the function for it</summary>

`np.logaddexp.reduce(a, axis=1)` is $\ln \sum_k e^{a_k}$ for each row, and does not overflow. It also gives the logarithm of the softmax.

</details>

## Theory

### Why the squared error answers with the mean

Suppose that for the same input, the answers $y_1, \dots, y_n$ are all right. The number $c$ with the smallest $\sum (y_i - c)^2$ is their mean. So a network with this loss learns the mean of all right answers. If they lie close together, that is what one wants. If they form two groups, the mean lies in the empty space between them.

The squared error is the special case of one bell with a fixed width: $-\ln p(y)$ is then $\frac{(y - \mu)^2}{2 \sigma^2}$ plus a constant.

### The logarithm of a sum

With $a_k = \ln \pi_k - \ln \sigma_k - \frac12 \ln (2\pi) - \frac{(y - \mu_k)^2}{2 \sigma_k^2}$, the loss of one example is

$$-\ln \sum_k e^{a_k}$$

If $y$ is 40 widths away from all centers, every $e^{a_k}$ rounds to 0, and the logarithm is $-\infty$. With the largest $a_k$ taken out, $a_{\max} + \ln \sum_k e^{a_k - a_{\max}}$, [one summand is 1](problem-155-stable-logsumexp), and all is well.

## Explanation

At the start of a training, the bells stand anywhere, and many values are far from all of them. A loss that cuts off densities at some small number has no slope there, and these examples teach nothing. With logarithms, a far value pulls the hardest.

The gradient shares each example among the bells: bell $k$ gets the part that its summand has in $p(y)$. So one bell ends up with the first group and one with the second. In the end it is the same thing as fitting a mixture by hand, only that all its numbers depend on the input.

A danger: if one bell stands exactly on one value and gets narrower and narrower, the loss falls without a limit. In practice one keeps $\ln \sigma$ above a bound.

To act, a robot must not take the mean. It draws from the distribution, or takes the center of the bell with the largest share. The same thought is behind [drawing the next word](txf-lm-temperature-topk-sampling), and behind diffusion models for actions and pictures: when there are several right answers, learn the distribution, not the average.

## Afterwards

<details>
<summary>What does a network with the squared error answer, if there are two groups of right answers?</summary>

The mean of all of them, which may lie between the groups where no answer is right.

</details>

<details>
<summary>What are the outputs of a mixture density network?</summary>

For each bell curve a share, a center and a width. The shares go through a softmax, and the width is given as a logarithm so that it stays positive.

</details>

<details>
<summary>Can the loss $-\ln p(y)$ of a density be negative?</summary>

Yes. A density is not a probability. A narrow bell is far higher than 1 at its center.

</details>
