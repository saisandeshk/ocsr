---
name: instance-based-probabilistic-naive-bayes-bernoulli
title: The words that are missing count as well (Bernoulli naive Bayes)
tags: [classification, probability, text]
difficulty: Intermediate
---

## Statement

A spam filter knows 5,000 words and notes for each mail which of them occur: 1 or 0. For each class it needs only one table, how often each word occurs in mails of this class. Then it asks how likely the mail is under each class. For that, a word that is *absent* counts too: if nearly every mail from colleagues says "regards" and this one does not, that is a hint.

*Naive Bayes* treats the words as independent within a class. With the share $\pi_k$ of a class and the probability $p_{kd}$ that the word $d$ occurs in it,

$$P(k \mid x) \;\propto\; \pi_k \prod_{d=1}^{D} p_{kd}^{\,x_d}\, (1 - p_{kd})^{1 - x_d}$$

- `bernoulli_fit(X, y, alpha=1.0)` returns the pair `(shares, p)` with the shapes $(K,)$ and $(K, D)$. `X` is $(N, D)$ with 0 and 1, and `y` is $(N,)$ with the classes $0$ to $K - 1$. If class $k$ has $n_k$ mails, and word $d$ occurs in $c_{kd}$ of them, then

$$p_{kd} = \frac{c_{kd} + \alpha}{n_k + 2\alpha}$$

- `bernoulli_posteriors(X, shares, p)` returns $P(k \mid x)$ for each row, $(N, K)$. Each row adds up to 1.

### Example

Three words, "free", "meeting", "regards". The first new mail has none of them. That alone speaks for spam, since the honest mails usually say "regards". Then a word that occurs in 60 % of the spam and in 40 % of the other mails: once in the table, and ten times.

```python
X = np.array([[1, 0, 0], [1, 0, 0], [0, 0, 0], [0, 1, 1], [0, 0, 1], [0, 1, 1]])
y = np.array([1, 1, 1, 0, 0, 0])
shares, p = bernoulli_fit(X, y)
print(p.round(2))
print(bernoulli_posteriors(np.array([[0, 0, 0], [0, 0, 1]]), shares, p).round(2))
for copies in (1, 10):
    p = np.repeat([[0.4], [0.6]], copies, axis=1)
    x = np.ones((1, copies))
    print(copies, bernoulli_posteriors(x, np.array([0.5, 0.5]), p).round(2))
```

```text output
[[0.2 0.6 0.8]
 [0.6 0.2 0.2]]
[[0.2 0.8]
 [0.8 0.2]]
1 [[0.4 0.6]]
10 [[0.02 0.98]]
```

### Rules

- Each class occurs in `y`. `alpha` is above 0.
- A mail over 5,000 words has a probability far below what a float can hold. The result must be right all the same.
- No loop over rows or words. Nothing that is passed in gets changed.

### Hints

<details>
<summary>Hint 1: sums instead of products</summary>

The logarithm of the product is a sum over $d$ of $x_d \ln p_{kd} + (1 - x_d) \ln(1 - p_{kd})$. As matrix products of `X` and `1 - X` with something of the shape $(D, K)$, it gives $(N, K)$ at once.

</details>

<details>
<summary>Hint 2: back to probabilities</summary>

Subtract the largest logarithm of each row before you take `np.exp`. That changes all classes by the same factor, which disappears when you divide by the sum.

</details>

## Theory

### Why the 2 stands in the denominator

$\alpha$ imagined mails with the word and $\alpha$ without it are added to each class. That makes $2\alpha$ mails in all. Without them, a word that was never seen in spam has the probability 0, and a single such word would make spam impossible, whatever else stands in the mail.

### What is naive

The words of a mail are not independent. "New" and "York" come together. If a word is in the table ten times under different names, its evidence is multiplied ten times, though it was one piece of evidence. That is what the last lines of the example show: 60 % become 98 %.

The *order* of the classes often survives this, because all classes are exaggerated alike. So naive Bayes can be a good classifier with useless probabilities.

## Explanation

The two matrix products are the whole model. One can put them into one: the score is $x \cdot w_k + b_k$ with $w_{kd} = \ln \frac{p_{kd}}{1 - p_{kd}}$ and the absent words collected in $b_k$. So this is a linear classifier, like [logistic regression](classification-training-loop), whose weights are found by counting instead of by descent. That makes it fast, and it can learn a new mail by raising a few counts.

There is a sister for word *counts*, the multinomial version. It ignores absent words, and suits long texts better. For short ones, where presence is what matters, this one is often ahead.

`BernoulliNB` in scikit-learn gives the same numbers. For columns with real numbers, there is a [version with normal distributions](instance-based-probabilistic-gaussian-naive-bayes).

## Afterwards

<details>
<summary>What does naive Bayes assume, and what happens if it is wrong?</summary>

That the columns are independent within a class. If several say the same, their evidence is counted several times, and the probabilities are much too sure.

</details>

<details>
<summary>What does the Bernoulli version do with a word that does not occur in a mail?</summary>

It counts it as evidence, with the probability $1 - p$ that a mail of this class does without the word.

</details>

<details>
<summary>Why is a small number added to the counts?</summary>

So that no probability is 0. A single word that was never seen in a class would rule it out.

</details>
