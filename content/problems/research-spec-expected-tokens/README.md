---
name: research-spec-expected-tokens
title: 'Speculative decoding: how far to write ahead'
tags: [language-models, inference, probability, papers]
difficulty: Intermediate
---

## Statement

In [speculative decoding](research-spec-acceptance) a small model drafts $\gamma$ tokens, and the large one checks them all in one run. The tokens are kept from the front up to the first one that is thrown away. After that, the large model writes one token itself, which costs no further run: it stands in the place of the one thrown away, or comes after the last one if all were kept.

So one run of the large model gives between 1 and $\gamma + 1$ tokens. How many on average, if each drafted token is kept with the probability $\alpha$, no matter what happened to the others?

Write `expected_tokens_accepted(alpha, gamma)`, which returns this average as a `float`.

### Example

If every second guess is right, a longer draft soon brings nothing more.

```python
for alpha in (0.5, 0.8, 0.95):
    means = [expected_tokens_accepted(alpha, gamma) for gamma in (1, 2, 4, 8, 16)]
    print(alpha, [round(mean, 2) for mean in means])
```

```text output
0.5 [1.5, 1.75, 1.94, 2.0, 2.0]
0.8 [1.8, 2.44, 3.36, 4.33, 4.89]
0.95 [1.95, 2.85, 4.52, 7.4, 11.64]
```

### Rules

- `alpha` lies between 0 and 1, both included. `gamma` is a whole number and at least 0.
- At `alpha = 1` every token is kept, and the answer is $\gamma + 1$.

### Hints

<details>
<summary>Hint 1: when is the third token there?</summary>

The first drafted token is kept with the probability $\alpha$. The second one is only looked at if the first was kept. With which probability are the first $k$ all kept?

</details>

<details>
<summary>Hint 2: an average from yes and no</summary>

Give each place of the draft a 1 if its token gets into the text, and a 0 if not. The number of tokens is the sum of these. The average of a sum is the sum of the averages, and the average of a 1 or 0 is the probability of the 1.

</details>

<details>
<summary>Hint 3: with a formula or without</summary>

You can add up $\gamma + 1$ numbers. There is a formula for this sum as well, but look at what it does when $\alpha$ is 1.

</details>

## Theory

### From the question to a sum

The drafted token at place $k$ gets into the text if it and all before it are kept, which has the probability $\alpha^k$. The token that the large model adds is always there, and we can write its 1 as $\alpha^0$. So the average is

$$1 + \alpha + \alpha^2 + \dots + \alpha^\gamma = \frac{1 - \alpha^{\gamma + 1}}{1 - \alpha}$$

For the formula, call the sum $S$ and multiply it by $\alpha$: all its terms move on by one, so $S - \alpha S = 1 - \alpha^{\gamma+1}$. Dividing by $1 - \alpha$ works for every $\alpha$ except 1.

### How far to write ahead

A draft of any length gives less than $\frac{1}{1 - \alpha}$ tokens: 2 at $\alpha = 0.5$, 5 at $\alpha = 0.8$. Each further drafted token costs a run of the small model, and it is used only with the probability $\alpha^k$. At some length it costs more than it brings. If a run of the small model takes a tenth of the time of the large one, a round takes $1 + 0.1\gamma$ units. At $\alpha = 0.8$ this makes $1.8 / 1.1 = 1.64$ tokens for each unit with $\gamma = 1$, and 2.4 with 4. The most is 2.47 with 6. With 16 it is down to 1.88 again.

## Explanation

The sum is the safe way, since it holds for $\alpha = 1$ too and there are never many terms. The formula needs the case of its own. Close to 1 it also loses digits, because both $1 - \alpha^{\gamma+1}$ and $1 - \alpha$ are then differences of nearly equal numbers.

That each token is kept independently and with the same probability is a simplification. In real text, stretches that anyone could guess alternate with hard ones: in a quotation or in code, long drafts survive, and at the beginning of a new thought the first guess is often wrong. Servers measure $\alpha$ while they run and change the length of the draft.

## Afterwards

<details>
<summary>What is the probability that the third drafted token gets into the text?</summary>

$\alpha^3$. It is kept only if the two before it were kept as well.

</details>

<details>
<summary>Half of the guesses are right. How many tokens does one run of the large model give at most, on average?</summary>

Fewer than 2, however long the draft is. The sum $1 + \frac12 + \frac14 + \dots$ never gets there.

</details>

<details>
<summary>How do you get the average number of things that happen, when each happens with a known probability?</summary>

Add up the probabilities. This holds even if the things depend on each other.

</details>
