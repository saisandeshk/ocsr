---
name: problem-187-causal-lm-shift
title: The next word, and the one after it
tags: [language-models, training, loss]
difficulty: Intermediate
---

## Statement

A language model learns from the question "what comes next?", asked at [every place of a text](lm-next-token-batches). One can ask more at once: what comes next, and what after that? The model gets a second output layer for this, and a third if one likes. Each place of the text then teaches several times as much. Some large models of today are trained in this way, which is called *multi-token prediction*.

Output layer $k$, counted from 0, predicts at place $t$ the token at place $t + k + 1$. Near the end of the text, this token does not exist.

- `shifted_targets(ids, heads, ignore=-100)` takes token ids $(B, T)$ and returns the targets for all output layers, $(\text{heads}, B, T)$. Where a target does not exist, `ignore` stands in its place.
- `multi_token_loss(logits, ids, weights)` takes the scores of all output layers, $(\text{heads}, B, T, V)$. For each layer, compute the mean cross-entropy over all places that have a target, with the natural logarithm. Return the sum of these means, each times the weight of its layer, as a `float`. `weights` is a list with one number for each layer.

```text
place        0  1  2  3  4
text         7  3  9  4  2
target 0     3  9  4  2  .
target 1     9  4  2  .  .
```

### Example

The text from above. Then a model that knows nothing about 10 tokens: each layer has the loss $\ln 10$, and the second one counts a third as much.

```python
ids = np.array([[7, 3, 9, 4, 2]])
print(shifted_targets(ids, heads=2))
print(round(multi_token_loss(np.zeros((2, 1, 5, 10)), ids, weights=[1.0, 0.3]), 3))
```

```text output
[[[   3    9    4    2 -100]]

 [[   9    4    2 -100 -100]]]
2.993
```

### Rules

- $T$ is larger than the number of layers, so each layer has at least one target.
- The places without a target count neither in the sum nor in the number to divide by.
- Scores can be 1,000 apart without an overflow.
- `ids` and `logits` are not changed.

### Hints

<details>
<summary>Hint 1: fill first, copy then</summary>

Make an array of the right shape that is full of `ignore`. Which part of the text goes into which part of layer $k$?

</details>

<details>
<summary>Hint 2: pick the right score</summary>

A target of $-100$ would pick the hundredth score from the end, without an error. So cut off the last places *before* you pick: layer $k$ has targets at the first $T - k - 1$ places.

</details>

## Theory

### What a second question is good for

After "the capital of", the next token says little: "France" and "Peru" are equally fine. A model that also has to say what comes after it needs a plan for more than one step. The inner layers are shared, and so they learn to look ahead.

The layers further ahead have a harder task and a higher loss. With full weight, they would pull the shared layers away from the main task. So they get a smaller one, such as 0.3, and often it is lowered during the training.

### What it is good for later

After the training, one can throw the extra layers away and has an ordinary model. Or one uses them: they say what will probably come next, and that is a free draft for [speculative decoding](research-spec-acceptance).

## Explanation

$-100$ is the number that PyTorch's `cross_entropy` ignores by default. A missing target must not be a real token. If the end is filled with 0, the model learns that token 0 comes at the end of every row.

An error of one place is the most common one here, and a dangerous one. If the targets are not shifted at all, the model has to predict the token that it sees at this place. The loss falls to nearly 0 within minutes, and the model has learned to copy.

## Afterwards

<details>
<summary>A model reaches a loss near 0 after a few minutes of training. Which mistake would you look for first?</summary>

Targets that are not shifted, or a mask that lets each place see the next one. Then the model only has to copy.

</details>

<details>
<summary>What is multi-token prediction?</summary>

Training with extra output layers that predict the token two, three or more places ahead. They teach the model to look ahead, and later their guesses can serve as drafts.

</details>
