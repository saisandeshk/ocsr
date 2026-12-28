---
name: dl-generative-gan
title: The forger learns from the judge (GAN)
tags: [generative-models, gan, gradients]
difficulty: Intermediate
---

## Statement

Two networks play against each other. The *forger* makes pictures from random numbers. The *judge* gets real and forged pictures and says how likely each is real. The judge learns to tell them apart, and the forger learns to be taken for real. At the end of a good game, the judge can only guess.

The judge gives a score $s$ for each picture, any number, and its probability is $D = \sigma(s) = 1 / (1 + e^{-s})$. Its loss is the usual one for yes or no:

$$L_\text{judge} = -\text{mean}\left(\ln D_\text{real}\right) - \text{mean}\left(\ln (1 - D_\text{fake})\right)$$

For the forger there are two choices, which sound like the same wish:

$$L_\text{sure} = \text{mean}\left(\ln (1 - D_\text{fake})\right), \qquad L_\text{hope} = -\text{mean}\left(\ln D_\text{fake}\right)$$

"Lower the probability of being found out", or "raise the probability of being believed". What the networks learn from is the slope with respect to the scores. So write losses *and* slopes.

- `judge_loss(real, fake)` takes the scores, $(N,)$ and $(M,)$, and returns three things: the loss as a `float`, $\partial L / \partial \text{real}$, $(N,)$, and $\partial L / \partial \text{fake}$, $(M,)$.
- `forger_loss(fake, sure=False)` returns the loss and its slope, $(M,)$: $L_\text{hope}$, or $L_\text{sure}$ if `sure` is `True`.

### Example

At the start, the forgeries are bad and the judge is certain: a score of $-6$. That is when the forger should learn the most. With the first wish it learns nothing at all.

```python
loss, on_real, on_fake = judge_loss(np.array([2.0, 0.0]), np.array([-6.0]))
print(round(loss, 3), on_real.round(3), on_fake.round(3))
for score in (-6.0, 0.0, 6.0):
    scores = np.array([score])
    sure, hope = (forger_loss(scores, way)[1][0] for way in (True, False))
    print(f"score {score:4}  slope if sure {sure:.3f}  if hope {hope:.3f}")
```

```text output
0.413 [-0.06 -0.25] [0.002]
score -6.0  slope if sure -0.002  if hope -0.998
score  0.0  slope if sure -0.500  if hope -0.500
score  6.0  slope if sure -0.998  if hope -0.002
```

### Rules

- Scores can be in the thousands in both directions. Losses and slopes stay finite and exact, without a warning.
- The slopes contain the division by $N$ or $M$ that comes from the mean.
- Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: the logarithm of a sigmoid</summary>

$-\ln \sigma(s) = \ln(1 + e^{-s})$, and $1 - \sigma(s) = \sigma(-s)$. With these two, every loss here is made of one function. `np.logaddexp(0, x)` computes $\ln(e^0 + e^x)$ without an overflow.

</details>

<details>
<summary>Hint 2: the slope of this function</summary>

The derivative of $\ln(1 + e^x)$ is $\sigma(x)$. What does the chain rule add if $x = -s$?

</details>

<details>
<summary>Hint 3: a sigmoid that does not overflow</summary>

`1 / (1 + np.exp(-s))` warns for $s = -1000$. But $\sigma(s) = e^{-\ln(1 + e^{-s})}$, and you have the exponent already.

</details>

## Theory

### The same wish, another slope

$$\frac{\partial L_\text{sure}}{\partial s} = -\frac{\sigma(s)}{M}, \qquad \frac{\partial L_\text{hope}}{\partial s} = -\frac{1 - \sigma(s)}{M}$$

Both are negative everywhere: the forger wants a higher score in either case, and both games end at the same place. But if the forgery is found out, $\sigma(s) \approx 0$, the first slope is almost 0 and the second almost $-1$. The first wish teaches most when nothing is left to learn. The second one teaches most when it is needed. It is called the *non-saturating* loss.

### What a good loss looks like here

If the judge can only guess, all scores are 0, and its loss is $2 \ln 2 = 1.386$. Its loss does *not* go to 0 in a game that goes well. A loss near 0 means that the judge has won, and the forger learns little from now on.

## Explanation

The two networks take turns: a step for the judge with the forger held still, and then a step for the forger. In PyTorch, `detach()` on the forged pictures does the first half. Forgetting it does not raise an error. The forger then learns from the judge's loss as well, in the wrong direction.

Losses of such a game cannot be read like those of a normal training. The loss of the forger may rise while its pictures become better, because the judge has become better as well. One has to look at the pictures, or measure them with something outside the game, such as the FID.

Working with scores in place of probabilities is what keeps the losses finite. For $s = -800$, $D$ is 0 as a float32 number, $\ln D$ is $-\infty$, and one such picture ruins the whole batch. In PyTorch, `binary_cross_entropy_with_logits` does it right.

## Afterwards

<details>
<summary>Why does the forger maximize ln D instead of minimizing ln(1 - D)?</summary>

At the start the judge finds out every forgery. There, the slope of ln(1 - D) is almost 0, and the forger learns nothing. The slope of ln D is largest exactly there.

</details>

<details>
<summary>What is the judge's loss when the forger has become perfect?</summary>

2 ln 2, about 1.386. The judge says one half for everything.

</details>

<details>
<summary>The judge's loss falls to nearly 0. Is that good news?</summary>

No. It tells all forgeries apart without effort, and the forger gets hardly any useful hint.

</details>
