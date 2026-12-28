---
name: rl-alignment-alignment-tax
title: What did the lesson in manners cost? (alignment tax)
tags: [llm, alignment, evaluation]
difficulty: Intermediate
---

## Statement

A language model was trained to be helpful, honest and careful. Has it become worse at mathematics on the way? This loss is called the *alignment tax*. One lets both versions take the same tests and compares. The mean over all tests says "0.8 points lost", and everybody is content. In the table behind it stands: 1 point won in four tests, and 8 lost in programming.

And a loss of 2 points in a test with 200 questions can be chance. How large is the error? Both versions have answered the *same* questions, and most of them in the same way. Only the questions on which they differ say anything. Let $b$ be the number of questions that were right before and are wrong now, $c$ the number of those that were wrong and are right now, and $n$ the number of all. In points of 100:

$$\text{loss} = 100 \cdot \frac{b - c}{n}, \qquad \text{error} = \frac{100}{n} \sqrt{b + c - \frac{(b - c)^2}{n}}$$

Write two functions.

- `change(before, after)` takes two arrays of bool, $(n,)$, for the same questions in the same order: whether each was answered right. It returns the pair `(loss, error)`.
- `tax(before, after)` takes two dictionaries from the name of a test to such an array. It returns the mean of the losses of all tests, each counting the same, and the list of the tests that have become worse for sure: those whose loss is larger than twice its error, the largest loss first.

### Example

```python
rng = np.random.default_rng(2)
before, after = {}, {}
tests = [("math", 1000, 0.03, 0.12), ("code", 500, 0.17, 0.10),
         ("facts", 1500, 0.02, 0.09), ("logic", 200, 0.10, 0.12)]
for name, n, breaks, mends in tests:
    old = rng.random(n) < 0.6
    luck = rng.random(n)
    before[name] = old
    after[name] = np.where(old, luck > breaks, luck < mends)
for name in before:
    loss, error = change(before[name], after[name])
    print(f"{name:6} loss {loss:5.1f} ± {error:.1f}")
mean, worse = tax(before, after)
print(f"mean {mean:.1f}, worse for sure: {worse}")
```

```text output
math   loss  -3.7 ± 0.9
code   loss   6.0 ± 1.6
facts  loss  -2.5 ± 0.6
logic  loss   1.0 ± 2.0
mean 0.2, worse for sure: ['code']
```

### Rules

- A negative loss is a gain. If the versions differ on no question, loss and error are 0.
- Tests with the same loss keep the order of the dictionary. Both dictionaries have the same names, and at least one.

### Hints

<details>
<summary>Hint 1: two counts</summary>

`before & ~after` is true where something was lost. What is the other one?

</details>

## Theory

### Why the pairs matter

Suppose that both versions have 60 percent of 1,000 questions right. If one treats them as two different groups of people, the error of the difference is 2.2 points. But they have seen the same questions. If they differ on 60 of them, the error is only 0.8. Everything that both can do, and everything that neither can do, drops out.

The formula is the standard deviation of the numbers $+1$, $-1$ and $0$, one for each question, divided by $\sqrt n$. It is the same thought as in [the test of McNemar](evaluation-mcnemar-test).

### A mean hides who pays

If one uses a model for programming, 4 points won in the knowledge of facts are of no help. So one looks at the list and not at the mean. And if one looks at twenty tests, one of them will be beyond two errors by chance alone. A loss that counts should show up again with other questions.

## Explanation

"For sure" is said in a loose way here: two errors are about 95 percent.

Where does the tax come from? The training rewards some answers and has nothing to say about the rest, and what is not used gets lost a little. One remedy is to mix in the old kind of examples. Another one is [a penalty for moving away](lm-kl-penalized-rewards) from the old model. The larger a model is, the smaller the tax seems to be, and for the largest ones some measured a gain: they get better at tasks because they follow the question more closely.

Refusing is a tax, too. A model that declines harmless questions about chemistry has lost something that a test of chemistry may not show.

## Afterwards

<details>
<summary>What is the alignment tax, and why is its mean over all tests not enough?</summary>

The ability that a model loses by being trained to behave. A small mean can hide a large loss in one test and small gains in the others.

</details>

<details>
<summary>Two models answer the same 1,000 questions. Which questions tell whether one is better?</summary>

Only those on which they differ. What both have right or both have wrong says nothing about the difference.

</details>
