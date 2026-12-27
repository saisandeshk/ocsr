---
name: lm-average-nll
title: One number for how good a model is
tags: [language-models, evaluation]
difficulty: Beginner
---

## Statement

Two models have read the same names. Which one is better? Show both of them names that neither has seen, and ask at every letter which probability the model had given to what really came. The better one is less surprised.

Multiplying all these probabilities would be the natural measure, but the product of a thousand of them is a number too small for a float. So one takes logarithms and adds them up, turns the sign around so that less is better, and divides by how many there are:

$$\text{loss} = -\frac{1}{N} \sum_{\text{all pairs}} \log p(\text{second} \mid \text{first})$$

Write `average_nll(words, probs, itos)`. It is called the average negative log-likelihood.

- `itos` is a list of the symbols, with the mark `.` in the first place. `probs[i, j]` is the probability of `itos[j]` after `itos[i]`.
- Every word is read with the mark in front and behind it, as when the [pairs were counted](lm-bigram-counts). The two pairs with the mark count like all others.

It returns a `float`.

### Example

This model is sure that a word begins with `a`. After that it gives an even chance to `a` and the end. The word `aa` has three pairs, with the probabilities 1, 0.5 and 0.5.

```python
probs = np.array([[0.0, 1.0], [0.5, 0.5]])
loss = average_nll(["aa"], probs, [".", "a"])
print(round(loss, 4), round(float(np.exp(-loss)), 4))
```

```text output
0.4621 0.63
```

### Rules

- The mean is over all pairs of all words. A long word counts more than a short one.
- If a pair has the probability 0, the loss is `inf`, without a warning from NumPy.

### Hints

<details>
<summary>Hint 1: collect first</summary>

Go through the pairs of all words and note the probability of each. Everything after that is one line.

</details>

<details>
<summary>Hint 2: the mean of what?</summary>

If you take the mean for each word and then the mean of these, a word with one letter counts as much as one with twelve. How many pairs are there in total?

</details>

<details>
<summary>Hint 3: the logarithm of 0</summary>

`np.errstate` turns off a warning for the lines inside it.

</details>

## Theory

### How to read the number

$e^{-\text{loss}}$ is the probability that the model gave to the right symbol on average, more exactly the geometric mean. In the example it is 0.63. The other way around, $e^{\text{loss}}$ is called the **perplexity**: among how many equally likely symbols the model was choosing, so to speak. A model that knows nothing has the loss $\log V$ and the perplexity $V$. For 27 symbols that is 3.3. A table of pairs gets to about 2.45 on English names.

The same number is the training loss of every large language model. "A loss of 2.0" means that the right token had a probability of $e^{-2} \approx 0.14$ on average.

## Explanation

The logarithm turns the product into a sum, and a sum of a million numbers of ordinary size is no problem. The product of the probabilities of a name of eight letters is around $10^{-9}$, and that of a page of text is below anything that a float can hold.

A mean over the words instead of the pairs gives another number, and usually a slightly worse one, since short words have the hard first letter in them as well and little else. Numbers from two programs can be compared only if both take the mean in the same way.

Measure on words that were not used for counting. On its own words, a table with a longer context always looks better, until it knows every name by heart.

## Afterwards

<details>
<summary>A language model has a loss of 2.3 with natural logarithms. How likely did it find the right token, on average?</summary>

$e^{-2.3} \approx 0.1$, so about as if it had chosen among ten equally likely ones. Its perplexity is 10.

</details>

<details>
<summary>What loss does a model have that knows nothing, with a vocabulary of $V$ symbols?</summary>

$\log V$, because each symbol gets the probability $1/V$.

</details>
