---
name: research-preference-reward-nll
title: "Some of the votes are wrong"
tags: [preferences, rlhf, loss, research-papers]
difficulty: Advanced
---

## Statement

A person compares 200 pairs in a row and at some point clicks the wrong button. For a [loss on comparisons](lm-reward-model-loss) this is a disaster: the more certain the model was, the harder the wrong vote pulls. The first large experiment with rewards from human votes therefore built the errors into the model. With a probability of $\epsilon$, a vote is a coin toss:

$$P(a) = (1 - \epsilon)\, \sigma(r_a - r_b) + \frac{\epsilon}{2} \qquad\qquad P(b) = 1 - P(a)$$

A vote $y$ is 1 for $a$, 0 for $b$, and $1/2$ if somebody finds them equal. The loss of a vote is

$$L = -\,y \log P(a) - (1 - y) \log P(b)$$

- `reward_model_nll(y, r_a, r_b, noise=0.0)` returns $L$, with $\epsilon$ as `noise`.
- `reward_model_nll_gradient(y, r_a, r_b, noise=0.0)` returns the derivative of $L$ with respect to $r_a$. The one for $r_b$ is the same with the other sign.

Both take numbers, or arrays of one shape, and return the same.

### Example

The model is ever more certain that `a` is better, but the vote is for `b`. Without noise the loss grows without end, and the vote pulls with full strength. If one in ten votes may be a coin toss, the model says at some point: this was a mistake.

```python
certain = np.array([0.0, 2.0, 5.0, 10.0])
for noise in (0.0, 0.1):
    print(reward_model_nll(0, certain, 0.0, noise).round(2))
    print(reward_model_nll_gradient(0, certain, 0.0, noise).round(2))
```

```text output
[ 0.69  2.13  5.01 10.  ]
[0.5  0.88 0.99 1.  ]
[0.69 1.85 2.88 2.99]
[0.45 0.6  0.11 0.  ]
```

### Rules

- `noise` lies between 0 and 1, and 0 is allowed.
- Differences can be in the thousands. Nothing overflows, there is no warning, and no result is `inf` or `nan`.
- No small number is added anywhere. Without noise, the loss for a difference of 1000 against the vote is 1000.

### Hints

<details>
<summary>Hint 1: symmetry</summary>

$P(b)$ is $P(a)$ with the two rewards exchanged. So one function is enough, for the logarithm of the probability that belongs to a difference $d$.

</details>

<details>
<summary>Hint 2: a sum inside of a logarithm</summary>

$P(a)$ is a sum of two terms, and for both you know the logarithm: $\log(1 - \epsilon) + \log\sigma(d)$ and $\log(\epsilon / 2)$. Which function adds two numbers that are given as logarithms?

</details>

<details>
<summary>Hint 3: the derivative</summary>

The derivative of $\log P(a)$ is $\frac{(1 - \epsilon)\, \sigma(d)\, \sigma(-d)}{P(a)}$. All factors are known as logarithms, so you can add and subtract, and only then take the exponential.

</details>

## Theory

### Why a certain model shrugs its shoulders

Take a vote for $b$ although $d = r_a - r_b$ is large. Without noise, $P(b) = \sigma(-d) \approx e^{-d}$, the loss is about $d$, and its slope is 1, however large $d$ gets.

With noise, $P(b)$ cannot fall below $\epsilon / 2$. So a single vote costs $\log(2 / \epsilon)$ at most, which is 3 for $\epsilon = 0.1$. The slope is

$$\frac{(1 - \epsilon)\,\sigma(d)\,\sigma(-d)}{P(b)} \approx \frac{(1 - \epsilon)\, e^{-d}}{\epsilon / 2} \to 0$$

The strongest pull now comes from pairs on which the model is moderately wrong. Contradictions beyond that are taken for errors.

## Explanation

Everything is computed with logarithms. `np.logaddexp` adds the two terms of the probability, and for $\epsilon = 0$ the second one is $\log 0 = -\infty$, which adds nothing. That is meant so here, and `np.errstate` keeps NumPy quiet about it.

If you go through $P$ itself, it is 0 for a large difference. Then a small number has to be added inside of the logarithm, as many programs do. That also puts a bound on the loss, but one that nobody has chosen on purpose, and the gradient beyond it is 0 or `nan`.

Votes of $1/2$ need no special case: they ask for equal rewards. In the experiment of 2017, people compared short films of a simulated robot, `noise` was 0.1, and pairs that nobody could judge were left out.

## Afterwards

<details>
<summary>What does a wrong vote do to a model that is certain of the opposite?</summary>

With the plain loss, it pulls with full strength, and the loss grows with the difference. That is why wrong votes hurt so much.

</details>

<details>
<summary>How does one build into the loss that some votes are wrong?</summary>

Assume that a small share of the votes is a coin toss. Then no result has a probability below $\epsilon / 2$, the loss has a ceiling, and the gradient of an extreme contradiction goes to 0.

</details>
