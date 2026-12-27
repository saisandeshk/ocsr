---
name: lm-repetition-penalties
title: Do not say it again
tags: [language-models, sampling, decoding]
difficulty: Intermediate
---

## Statement

A model that has written "I do not know. I do not know." finds nothing more likely than writing it once more. Each round makes the next one more probable, and at a low temperature it never leaves the circle. The usual way out is to lower the scores of all tokens that were written already, before the next one is drawn.

There are three such penalties. Write `apply_penalties(logits, generated_ids, rep, freq, pres)`, which applies all of them. `logits` holds one score for each of the $V$ tokens, and `generated_ids` the tokens written so far. For every token that was written at least once, with $c$ as the number of times:

1. The *repetition penalty* moves its score away from the top by the factor `rep`: a positive score is divided by it, a negative one multiplied by it.
2. Then the *frequency penalty* takes off `freq` for each time, $\text{freq} \cdot c$, and the *presence penalty* takes off `pres` once.

A token that was never written keeps its score. Return the new scores.

### Example

Token 0 was written twice, token 1 once. The first score goes $2 \to 1 \to 1 - 2 \cdot 0.5 - 0.25$, and the second $-1 \to -2 \to -2 - 0.5 - 0.25$.

```python
z = np.array([2.0, -1.0, 0.5, 3.0])
print(apply_penalties(z, [0, 0, 1], rep=2.0, freq=0.5, pres=0.25))
```

```text output
[-0.25 -2.75  0.5   3.  ]
```

### Rules

- `rep` counts once for each token, no matter how often it was written. It is at least 1, and 1 changes nothing. `freq` and `pres` are 0 when they are not given.
- `generated_ids` is a list, and it may be empty.
- The scores may be whole numbers. They are not changed.

### Hints

<details>
<summary>Hint 1: a table of counts</summary>

You need the number of times for each of the $V$ tokens, most of them 0. `np.bincount` counts the values of a list. Look up what its argument `minlength` is for, and what it does with an empty list.

</details>

<details>
<summary>Hint 2: two groups</summary>

Which tokens were written and have a score above 0? Which were written and have one at 0 or below? A mask for each, joined with `&`, says where to divide and where to multiply.

</details>

<details>
<summary>Hint 3: take the sign from the old scores</summary>

If you change the positive ones first and then ask again which are negative, are the answers still the right ones? Compute the masks once, from the scores as they came.

</details>

## Theory

### Why the sign matters

The penalty has to lower the score. $2 / 1.5 = 1.33$ is lower than 2, but $-2 / 1.5 = -1.33$ is higher than $-2$: divided, a token with a negative score would become more likely because it was already written. Multiplying gives $-3$, which is lower.

### What each of them does to the odds

Softmax sees only differences between scores. Taking $s$ off one score divides its odds against every token that was not written by $e^{s}$. A frequency penalty of 0.5 divides them by 1.65 for each time, whatever the scores are.

The repetition penalty has no such rule. It depends on where the zero lies, and the zero means nothing to a softmax: add 5 to all scores, and the probabilities stay the same, yet a score that went from 2 to 1 now goes from 7 to 3.5. The same `rep` can be mild for one model and harsh for another.

## Explanation

The counts give both the mask, `counts > 0`, and the factor of the frequency penalty, so no loop over the tokens is needed. With a loop over `generated_ids` it is tempting to divide each time a token comes up, which would punish the third time with the factor cubed. The original rule looks only at whether a token was there.

The Hugging Face library has the first penalty as `repetition_penalty`, and it counts the tokens of the prompt as written too. The other two are known from hosted interfaces as `frequency_penalty` and `presence_penalty`.

All three also hit words that have to come again: names, brackets in code, the word "the". Large values make a text that avoids its own subject. Values such as 1.1 for `rep` or 0.3 for `freq` are usual.

## Afterwards

<details>
<summary>Why is a negative score multiplied by the repetition penalty, and not divided?</summary>

Divided by a number above 1, a negative score comes closer to 0, so it rises, and the token becomes more likely. Multiplied, it falls.

</details>

<details>
<summary>What is the difference between a frequency and a presence penalty?</summary>

The frequency penalty grows with each time that a token was written. The presence penalty is taken off once, as soon as it was written at all.

</details>

<details>
<summary>Someone adds the same number to all scores. Which of the penalties now acts differently?</summary>

The repetition penalty, because it scales the score itself. The other two subtract, and softmax sees only the differences.

</details>
