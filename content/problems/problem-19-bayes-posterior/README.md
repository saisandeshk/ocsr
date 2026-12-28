---
name: problem-19-bayes-posterior
title: What does a positive test tell you?
tags: [math, probability, bayes, log-space]
difficulty: Intermediate
---

## Statement

An illness has one person in a thousand. A test finds it in 99% of the ill, and raises a false alarm in 2% of the healthy. Your result is positive. The chance that you are ill is below 5%. Most people, and many doctors, guess something near 99%.

What if a second test is positive too, and a third? Then it pays to think in *odds*: how many times more likely "ill" is than "healthy". Every result multiplies the odds with a fixed number, the one that says how much better it fits an ill person than a healthy one:

$$\frac{P(\text{ill})}{P(\text{healthy})} \;\to\; \frac{P(\text{ill})}{P(\text{healthy})} \cdot \frac{P(\text{result} \mid \text{ill})}{P(\text{result} \mid \text{healthy})}$$

Write two functions. `prior` is the share of ill people, `hit` the chance of a positive result for an ill person, and `false_alarm` that for a healthy one.

`posterior(prior, hit, false_alarm, results)` returns the probability of being ill after these results, as a `float`. `results` is a list with `True` for a positive and `False` for a negative one.

`positives_needed(prior, hit, false_alarm, sure)` returns how many positive results in a row it takes, with no negative one, until the probability is at least `sure`, as an `int`.

### Example

One positive result says little, two say more, and three settle it. A negative one in between throws the answer back a long way.

```python
for results in ([], [True], [True, True], [True, True, True], [True, False, True]):
    print(round(posterior(0.001, 0.99, 0.02, results), 4))
print(positives_needed(0.001, 0.99, 0.02, sure=0.99))
```

```text output
0.001
0.0472
0.7104
0.9918
0.0244
3
```

### Rules

- The results do not depend on each other, once it is given whether the person is ill.
- All probabilities lie strictly between 0 and 1, and `hit` is larger than `false_alarm`.
- `posterior` also has to work for several thousand results, for which a product of probabilities would be rounded to 0.
- If `prior` is at least `sure`, no result is needed.
- The tests do not ask for cases in which `sure` is met exactly, up to `1e-9`.

### Hints

<details>
<summary>Hint 1: what a negative result says</summary>

With which number does it multiply the odds? The chances of a negative result follow from `hit` and `false_alarm`.

</details>

<details>
<summary>Hint 2: thousands of results</summary>

A product of thousands of numbers leaves the range of floats. What becomes of the product if you store the logarithm of the odds?

</details>

<details>
<summary>Hint 3: back to a probability</summary>

If the odds are 3 to 1, the probability is 3/4. What is it for the odds $o$? And how do you write it so that neither a very large nor a very small $o$ does harm?

</details>

## Theory

### Why the odds are easier than the probability

By [Bayes' theorem](math-conditional-probability-bayes),

$$P(\text{ill} \mid r) = \frac{P(\text{ill})\, P(r \mid \text{ill})}{P(r)}, \qquad P(\text{healthy} \mid r) = \frac{P(\text{healthy})\, P(r \mid \text{healthy})}{P(r)}$$

Divide one by the other. $P(r)$, the only number that is hard to find, cancels. What is left is the rule from above. The odds after the first result are the starting odds for the second.

With logarithms, the products become sums. Every result adds a number, its *weight of evidence*:

$$\ln \text{odds} = \ln \frac{\text{prior}}{1 - \text{prior}} + \sum_r \ln \frac{P(r \mid \text{ill})}{P(r \mid \text{healthy})}$$

And from the log-odds $z$ back to the probability, one gets $\frac{1}{1 + e^{-z}}$, the sigmoid.

### Among 100,000 people

100 are ill, and 99 of them get a positive result. 99,900 are healthy, and 2% of them, 1998, get one as well. So 99 of 2097 positive results are right, 4.7%. The test is good. There are so many healthy people that their few false alarms still outnumber the ill.

## Explanation

A positive result multiplies the odds by $0.99 / 0.02 = 49.5$. A negative one multiplies them by $0.01 / 0.98$, about 1/98. So a negative result weighs more here than a positive one, since false alarms are more common than misses.

The step "independent" deserves doubt. If the same substance in the blood fools the test every time, three tests say no more than one.

Logistic regression has the same form: a start value plus a sum of contributions, put through the sigmoid. Its weights can be read as weights of evidence. Naive Bayes for spam adds up one number per word, also in logarithms, since a long mail has thousands of words.

$1 / (1 + e^{-z})$ overflows in Python for $z$ below $-709$. For negative $z$ one writes $e^z / (1 + e^z)$.

## Afterwards

<details>
<summary>How does a result change the odds of a hypothesis?</summary>

It multiplies them by $P(\text{result} \mid \text{true}) / P(\text{result} \mid \text{false})$.

</details>

<details>
<summary>A good test is positive. Why can the illness still be unlikely?</summary>

If it is rare, the few false alarms among the many healthy people outnumber the ill.

</details>

<details>
<summary>Why does one add log-odds instead of multiplying probabilities?</summary>

A product of thousands of probabilities is rounded to 0. The sum of their logarithms is an ordinary number.

</details>
