---
name: lm-top-p-nucleus-sampling
title: Draw only from the top (top-p)
tags: [language-models, sampling, top-p]
difficulty: Intermediate
---

## Statement

A model that draws from all of its 50,000 tokens goes wrong sooner or later. Each of the unlikely ones has almost no chance, but there are so many of them that together they often hold a tenth of the probability. Then every tenth token is one that nobody would write there, and the text goes on from it.

*Top-p sampling*, also called nucleus sampling, draws only from the top of the list. It sorts the tokens by probability and keeps the smallest number of them that together reach the share `p`.

Write `top_p_filter(probs, p)`. `probs` has the shape $(V,)$ and adds up to 1. Return an array of the same shape in which the tokens that are kept have their probabilities scaled so that they add up to 1 again, and all others have 0.

```text
p = 0.8

most likely first    0.5    0.3    0.15   0.05
sum so far           0.5    0.8    0.95   1.0
                     keep   keep   0      0
                            here p is reached
```

### Example

When the model is unsure, many tokens are kept, and when it is sure, a single one can be enough.

```python
print(top_p_filter(np.array([0.05, 0.5, 0.15, 0.3]), 0.8))
print(top_p_filter(np.array([0.02, 0.95, 0.02, 0.01]), 0.8))
```

```text output
[0.    0.625 0.    0.375]
[0. 1. 0. 0.]
```

### Rules

- The token with which the sum reaches `p` is kept, so there is always at least one. `p` is above 0 and at most 1.
- Among tokens that are equally likely, the one with the lower index comes first.
- Sums of floats are off in their last digits: `0.7 + 0.1 + 0.1` gives `0.8999999999999999`. Take `p` as reached when less than `1e-9` is missing.
- Every token stays at its place, and `probs` is not changed.

### Hints

<details>
<summary>Hint 1: from the list of places to the places</summary>

`np.argsort` returns no sorted values but the indexes in sorted order. With them you can read the probabilities in order, and later write to the right places. How do you make it sort downwards, and keep the order of equal ones?

</details>

<details>
<summary>Hint 2: how many to keep</summary>

Look at the running sums, `np.cumsum`. How many of them are still below `p`? The token that comes after those is the one that reaches it.

</details>

<details>
<summary>Hint 3: writing back</summary>

Start with zeros. For the indexes that are kept, copy the probabilities from `probs`. At the end, divide by the sum of what is there.

</details>

## Theory

### Why not a fixed number of tokens

*Top-k sampling* always keeps, say, the 50 best. After "The capital of France is", one token has nearly all the probability, and 49 wrong ones are kept with it. After "My favorite food is", hundreds are fine, and most of them are lost. The number of good tokens changes from word to word. A share of the probability follows it: the surer the model is, the fewer tokens it takes to reach 0.9.

### What scaling does

Dividing by the sum of what is kept leaves the odds between the kept tokens as they were. The result is the distribution of the model under one condition: the token is among those at the top. Without the division, the numbers would add up to less than 1, and a function that draws by them would refuse or, worse, go wrong in silence.

## Explanation

The number of sums that lie below `p`, plus one, is the number of tokens to keep. `np.searchsorted` finds it by binary search, since the sums only grow. The small tolerance decides the case in which a sum should be exactly `p` and rounding put it a hair below: without it, one more token would be let in.

A common mistake is the mask `cumsum <= p`. It drops the very token that reaches `p`. When the first token has 0.95 and `p` is 0.9, nothing is left at all, and the division by 0 gives `nan`. Another is to forget the way back: `probs[order]` is sorted, and returning it that way gives each probability to the wrong token.

The Hugging Face library works on scores instead: it sorts them, takes the softmax and the running sum, and sets the scores that fall away to $-\infty$, so that the next softmax does the scaling. The temperature comes before the filter there. The order matters, since a higher temperature moves probability to the end of the list and lets more tokens in.

## Afterwards

<details>
<summary>What does top-p sampling with p = 0.9 keep?</summary>

The smallest number of the most likely tokens whose probabilities add up to at least 0.9. They are then scaled so that they add up to 1.

</details>

<details>
<summary>What does top-p do better than keeping the 50 most likely tokens?</summary>

The number follows the model. Where it is sure, one or two tokens are kept, and where many continuations are fine, many.

</details>

<details>
<summary>The most likely token has 0.95 and p is 0.9. What is kept?</summary>

That one token. The token that reaches p always stays, so there is never nothing left.

</details>
