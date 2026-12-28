---
name: lm-temperature-data-mixtures
title: How much of each language?
tags: [data, language-models]
difficulty: Intermediate
---

## Statement

You have 900 billion tokens in English, 90 billion in Spanish and 1 billion in Swahili. If a model reads them as they are, one in a thousand tokens is Swahili, and it will never speak it. If every language gets a third, the model reads the same Swahili pages hundreds of times and learns them by heart. The usual way out has two knobs.

The first is a *temperature* $\tau \ge 1$. A source with $n_i$ tokens gets a share in proportion to

$$n_i^{\,1/\tau}$$

With $\tau = 1$, that is its size. The larger $\tau$, the more even the shares.

The second is a limit: no source may be read more than `most` times in the whole training. If the shares would ask for more from a source, it gets exactly as many tokens as it can give. What is missing is shared among the others, in proportion to their $n_i^{1/\tau}$. This can push another source over the limit, so one has to check again.

- `shares(sizes, temperature)` returns the shares, $(S,)$, without the limit.
- `plan(sizes, temperature, total, most)` returns how many tokens to take from each source, $(S,)$, for a training with `total` tokens. If all sources together cannot give that many, raise a `ValueError`.

### Example

The three languages from above, for a training on a trillion tokens in which no page is read more than 8 times.

```python
sizes = np.array([900e9, 90e9, 1e9])
for temperature in (1.0, 2.0, 5.0):
    tokens = plan(sizes, temperature, total=1000e9, most=8)
    print(temperature, shares(sizes, temperature).round(3), end="  ")
    print("tokens", (tokens / 1e9).round(), " times", (tokens / sizes).round(1))
```

```text output
1.0 [0.908 0.091 0.001]  tokens [908.  91.   1.]  times [1. 1. 1.]
2.0 [0.741 0.234 0.025]  tokens [754. 238.   8.]  times [0.8 2.6 8. ]
5.0 [0.53  0.334 0.136]  tokens [608. 384.   8.]  times [0.7 4.3 8. ]
```

### Rules

- All sizes are above 0, and `most` is above 0 and need not be a whole number.
- The plan adds up to `total`, up to rounding.
- `sizes` can hold whole numbers and is not changed.

### Hints

<details>
<summary>Hint 1: who is over the limit</summary>

Share the total among all sources. Which ones get more than `most` times their size? Fix those at the limit. What is left of the total for the others?

</details>

<details>
<summary>Hint 2: when to stop</summary>

Repeat it with the sources that are not fixed yet, until none of them is over the limit. Each round fixes at least one, so it ends.

</details>

## Theory

### What the temperature does to a ratio

If one language has 100 times as many pages as another, its share is $100^{1/\tau}$ times as large: 100 times with $\tau = 1$, 10 times with 2, and 2.5 times with 5. The order of the languages always stays.

It is the same idea as with the [random words](research-ns-unigram-noise) of word2vec, where the power is $\frac34$, and with the temperature of a softmax: $n^{1/\tau} = e^{\ln n / \tau}$ is a softmax over the logarithms of the sizes.

### Why repeated reading has an end

The first time that a model reads a page, it learns most. Measurements show that up to about four times, a repeated page is nearly as good as a new one. After about ten times, it brings hardly anything, and the model begins to know it by heart. So the limit is not a matter of taste. It belongs somewhere between 4 and 10.

## Explanation

If one fixes only the *worst* source in each round, the result is the same. A source that is over the limit in one round stays over it, because later rounds only give more to those that are left.

The shares decide in which order the training sees the sources, too: for every batch, the source is drawn at random with these probabilities. So a language is not read all at once and then forgotten.

For different kinds of text instead of languages, such as code, books and web pages, one usually finds the shares by trying: small models with many mixtures, measured on what the large one should be able to do.

## Afterwards

<details>
<summary>What does a temperature do to the shares of the sources in a mixture of training data?</summary>

It evens them out. The share grows with the size to the power of 1/τ, so small sources get more than their size, and the order stays.

</details>

<details>
<summary>Why does one limit how often a source is read in a training?</summary>

After a few times, a repeated page teaches hardly anything new, and the model starts to learn it by heart.

</details>
