---
name: txf-modern-logit-scaling
title: "How undecided should a new model be?"
tags: [transformers, initialization, llm]
difficulty: Intermediate
---

## Statement

A model that has learned nothing should find every word about equally likely. If its first scores are too large, it is certain of a random word instead, and the training spends its beginning on taking that back. This happens when a model uses [its word vectors at both ends](txf-modern-untied-embeddings) and their numbers have the size 1: then the scores have the size $\sqrt d$. T5 divides them by exactly that.

**The scaling.** `scale_logits_before_softmax(logits, d_model)` returns the scores divided by $\sqrt{d}$.

**The measurement.** `effective_choices(logits)` says between how many words the softmax hesitates, one number for each row: `(..., V)` gives `(...)`. It is 1 if the model is certain, and `V` if all words are equally likely. With the probabilities $p$ of the softmax:

$$n = e^{H} \qquad H = -\sum_j p_j \log p_j$$

### Example

Three models with vectors of 16, 256 and 4096 numbers, and 1000 words, all with random vectors. Without the scaling, the choice gets narrower as the model gets wider. With it, all three hesitate between about 600 words.

```python
rng = np.random.default_rng(0)
for d in (16, 256, 4096):
    logits = rng.normal(size=(20, d)) @ rng.normal(size=(1000, d)).T
    scaled = scale_logits_before_softmax(logits, d)
    before, after = effective_choices(logits), effective_choices(scaled)
    print(d, before.mean().round(1), after.mean().round(1))
```

```text output
16 20.5 599.9
256 1.7 609.9
4096 1.1 607.7
```

### Rules

- Scores can be in the thousands. The result is exact there too, and nothing overflows.
- A score can be $-\infty$: the word is forbidden, has the probability 0, and adds nothing to the sum. At least one score in each row is finite.
- The scores that are passed in stay as they were.

### Hints

<details>
<summary>Hint 1: try the ends</summary>

What is $H$ if one probability is 1 and the others are 0? NumPy gives `nan` for `0 * np.log(0)`. What do you want there?

</details>

<details>
<summary>Hint 2: do not go through p</summary>

$\log p_j$ can be computed from the scores without taking the logarithm of a tiny number. What is the logarithm of a softmax, written out?

</details>

<details>
<summary>Hint 3: the forbidden words</summary>

There, $\log p$ is $-\infty$ and $p$ is 0. Replace the logarithm by a finite number wherever the score is $-\infty$, before you multiply.

</details>

## Theory

### Where the root comes from

A score is a dot product of two vectors with $d$ numbers. If all of them are independent, with mean 0 and spread 1, each of the $d$ products has variance 1, and the sum has variance $d$. So the scores have the spread $\sqrt d$, and dividing by it gives 1. It is the same argument as for the [scores of attention](seq-attention-scaled-dot-product).

### How many choices are left

Let the scores be normal with spread $\sigma$, and $V$ large. The mean of $e^{z}$ is $e^{\sigma^2/2}$ then, and the mean of $z$ under the softmax is $\sigma^2$. That gives

$$H = \log \sum_j e^{z_j} - \sum_j p_j z_j \approx \left(\log V + \tfrac{\sigma^2}{2}\right) - \sigma^2 = \log V - \tfrac{\sigma^2}{2}$$

For $\sigma = 1$ the model hesitates between $V e^{-1/2}$ words, about 61% of them. For $\sigma = 4$, with 16 numbers in a vector, $e^{-8}$ would leave less than one of 1000. The formula no longer holds there, but the direction is right.

## Explanation

The largest score is subtracted first, so no exponential is larger than 1. Then $\log p = z - \log \sum e^{z}$ stays exact, even where $p$ itself is too small for a float and becomes 0. For such a word, 0 times a finite logarithm is 0, as it should be. Only a forbidden word needs care, because its logarithm is $-\infty$.

A quick check for your own models follows from this: the first loss should be close to $\log V$, which is 10.8 for the 50 257 words of GPT-2. If it is 50 or 100, the scores are too large at the start.

T5 is one of two ways to get there. GPT-2 lets its word vectors start with a spread of 0.02 instead, so its first scores have a spread of about $0.02 \cdot \sqrt{768} \approx 0.55$, and nothing has to be scaled.

## Afterwards

<details>
<summary>What should the loss of a fresh language model be?</summary>

About $\log V$, the loss of a model that finds all words equally likely. If it is much larger, the first scores are too large.

</details>

<details>
<summary>Why are dot products of vectors with d numbers divided by the root of d?</summary>

With independent numbers of spread 1, the sum has variance $d$, so its size is $\sqrt d$. After the division it no longer depends on the width.

</details>

<details>
<summary>What does e to the power of the entropy say?</summary>

Between how many equally likely choices a model would be as undecided as it is now. 1 is certain, `V` is no idea at all.

</details>
