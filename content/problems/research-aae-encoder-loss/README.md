---
name: research-aae-encoder-loss
title: Codes that a judge takes for dice (adversarial autoencoder)
tags: [generative-models, autoencoder, gan]
difficulty: Advanced
---

## Statement

An autoencoder writes a picture as a short code and reads it again. To make *new* pictures, one would like to roll dice for a code and decode it. But the codes of a plain autoencoder lie anywhere, say around 40, and what the dice say was never seen by the decoder. A [variational autoencoder](dl-generative-vae) pushes the codes into place with a formula. The *adversarial* autoencoder uses a judge, as in a [GAN](dl-generative-gan). The judge gets codes and real dice rolls and has to tell them apart. The encoder learns to fool it. So one can choose any dice, even some for which there is no formula.

Each round of the training has three parts:

1. Encoder and decoder learn to give the picture back.
2. The judge learns to tell dice rolls from codes.
3. The encoder learns to fool the judge.

Here a code is a single number, and the judge is a logistic regression on $1$, $z$ and $z^2$, with the three weights $w$. It says $D(z) = \sigma(w_0 + w_1 z + w_2 z^2)$, the probability that $z$ comes from the dice.

- `judge_gradient(w, dice, codes)` returns the slope of the judge's loss with respect to $w$, $(3,)$. `dice` is $(N,)$, `codes` is $(M,)$:

$$L_\text{judge} = -\frac{1}{N} \sum_n \ln D(\text{dice}_n) - \frac{1}{M} \sum_m \ln \left( 1 - D(\text{code}_m) \right)$$

- `fooling_gradient(w, codes)` returns the slope of the encoder's loss with respect to each code, $(M,)$:

$$L_\text{fool} = -\frac{1}{M} \sum_m \ln D(\text{code}_m)$$

`features(z)` is there for you, and so is `train(rounds)`, which plays all three parts with your two functions, for "pictures" that are single numbers around 10 with the spread 2.

### Example

The codes begin around 1 with the spread 0.2. After 2000 rounds they look like dice rolls with the mean 0 and the spread 1, and the pictures still come back.

```python
for rounds in (0, 100, 500, 2000):
    encode, decode = train(rounds)
    x = np.random.default_rng(1).normal(10, 2, size=5000)
    z = encode(x)
    print(f"{rounds:4}  mean {z.mean():5.2f}  spread {z.std():.2f}",
          f" error {np.mean((decode(z) - x) ** 2):.3f}")
```

```text output
   0  mean  1.00  spread 0.20  error 83.777
 100  mean -0.32  spread 0.29  error 24.601
 500  mean  0.21  spread 1.00  error 0.002
2000  mean -0.01  spread 1.00  error 0.000
```

### Rules

- The scores $w_0 + w_1 z + w_2 z^2$ lie between $-500$ and $500$.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the slope of a logistic regression</summary>

With the score $s$, the derivative of $-\ln \sigma(s)$ is $-(1 - \sigma(s))$, and that of $-\ln(1 - \sigma(s))$ is $\sigma(s)$. From $s$ to the weights, one more factor follows: the features.

</details>

<details>
<summary>Hint 2: from the score to the code</summary>

For the encoder, the weights stand still and the code moves. How much does $w_0 + w_1 z + w_2 z^2$ change if $z$ grows a little?

</details>

## Theory

### What this judge can see

Suppose the codes have the same mean and the same spread as the dice, but another shape: two heaps instead of one hill, say. A judge with $1, z, z^2$ cannot see that. It can compare the mean of $z$ and the mean of $z^2$, and nothing else. When both agree, all its weights go to 0, it says one half for every code, and the encoder has nothing more to learn.

So the judge decides what "looks like the dice" means. A small network in its place sees much more, and forces the codes into the full shape.

### Why the codes do not all collapse

The encoder could fool the judge with a single good code for all pictures, or so it seems. But then the spread of the codes is 0, the judge sees this in $z^2$, and the first part of the round fails as well: from one code, the decoder cannot tell which picture was meant.

## Explanation

Compare the two slopes at the same code. The judge moves its weights so that $D$ becomes smaller there, and the encoder moves the code so that $D$ becomes larger. Both use $\sigma(s)$, and each holds the other still.

The encoder's loss is the second wish of the [forger](dl-generative-gan), $-\ln D$, for the same reason: at the start the judge is sure, and the other loss would have no slope.

What is gained over the KL term of a VAE? That term needs a formula for the density of the dice. A judge needs only samples. In the paper, the codes are pushed into a spiral and into ten separate clouds, one for each digit. What is lost is the calm. A game between two networks can swing back and forth, and in the example, too, the mean of the codes wanders a little around 0 to the end.

## Afterwards

<details>
<summary>Why can one not roll dice for a code and decode it with a plain autoencoder?</summary>

Its codes lie wherever the training has put them. The decoder has never seen the places where the dice fall, and gives nonsense there.

</details>

<details>
<summary>How does an adversarial autoencoder bring its codes into the wanted distribution?</summary>

A judge learns to tell codes from samples of that distribution, and the encoder learns to fool it.

</details>

<details>
<summary>What is the advantage of a judge over the KL term of a VAE?</summary>

It needs only samples of the wanted distribution and no formula for its density.

</details>
