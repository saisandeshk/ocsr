---
name: research-gpt3-continuation-logprob
title: "How likely is this answer?"
tags: [transformers, llm, evaluation]
difficulty: Intermediate
---

## Statement

A language model can take a multiple-choice test without writing a word. You put each answer after the question and compute the probability that the model gives to it there. The answer with the highest one is its choice. GPT-3 was measured this way, and many tests of language models still work like this.

The probability of an answer is the product of the probabilities of its tokens, each given everything before it. A product of many small numbers gets too small for a float, so you add logarithms instead.

**One answer.** `continuation_logprob(log_probs, tokens, start)` takes a text of `T` tokens, `tokens` of shape `(T,)`. The question is `tokens[:start]` and the answer is `tokens[start:]`. `log_probs` has the shape `(T, V)`: row `t` holds the logarithms of the probabilities of all `V` words at position `t`, given the tokens before `t`. It returns

$$\log p(\text{answer} \mid \text{question}) = \sum_{t = \text{start}}^{T-1} \text{log\_probs}[t, \text{tokens}[t]]$$

**Several answers.** `best_continuation(candidates, start)` takes a list of pairs `(log_probs, tokens)`, one for each answer to the same question. It returns the index of the best one. Every token more makes the sum smaller, so a long answer would lose against a short one. Compare the **mean** over the tokens of an answer.

### Example

The question is one token long. The first answer is a single token with the probability 0.2. The second has two tokens with 0.5 and 0.3, so its probability is 0.15. As a whole it is less likely, and by token it is likelier.

```python
question = [0.4, 0.3, 0.3]
p_short = np.array([question, [0.7, 0.1, 0.2]])
p_long = np.array([question, [0.3, 0.5, 0.2], [0.6, 0.1, 0.3]])
short = np.log(p_short), np.array([0, 2])
long = np.log(p_long), np.array([0, 1, 2])
for log_probs, tokens in (short, long):
    print(round(np.exp(continuation_logprob(log_probs, tokens, 1)), 3))
print("best:", best_continuation([short, long], 1))
```

```text output
0.2
0.15
best: 1
```

### Rules

- The tokens of the question do not count, neither for the sum nor for the mean.
- `continuation_logprob` returns a `float`, and `0.0` when no token comes after the question. It has no loop: an answer may be a whole document.
- `best_continuation` returns an `int`. Every answer has one token or more. Of equally good answers, the first one wins.
- Stay with logarithms. A text of 2000 tokens has a probability that rounds to 0.

### Hints

<details>
<summary>Hint 1: one number from each row</summary>

From row `start` you want the number in column `tokens[start]`, from the next row the one in column `tokens[start + 1]`. Write down the pairs of row and column for the example.

</details>

<details>
<summary>Hint 2: two arrays as an index</summary>

`a[rows, columns]` with two arrays of the same length takes one element for each pair. `a[:, columns]` is something else: it takes whole columns. See [indexing](dl-tensor-indexing-slicing).

</details>

<details>
<summary>Hint 3: the mean over the right number</summary>

How many tokens does an answer have, if its text has `T` tokens and the question `start` of them?

</details>

## Explanation

`log_probs[np.arange(start, T), tokens[start:]]` pairs each row with the column of its token and takes one number for each position. The sum of nothing is 0, which is right: the probability of adding nothing is 1.

Whether you compare sums or means is a decision about the test, not a detail. The sum is the probability of the whole answer and prefers short ones. The mean compares how surprised the model is by each token. The paper on GPT-3 used the mean for most tests. For a few, it divided by how likely the answer is without its question, so that an answer that is common everywhere gains nothing from that.

One shift is hidden in the input. A real model reads tokens and returns, at position `t`, scores for the token at `t + 1`. In `log_probs`, that has been put right already: row `t` belongs to token `t`. When you take the output of a model as it is, you need the rows from `start - 1` to `T - 2`. If you forget the shift, all numbers look plausible and the results of the test are near chance.

## Afterwards

<details>
<summary>Why does one add log-probabilities instead of multiplying probabilities?</summary>

The product of many numbers below 1 soon rounds to 0, and then all long texts look the same. The sum of the logarithms stays an ordinary number and has the same order.

</details>

<details>
<summary>Why does the mean over tokens often choose another answer than the sum?</summary>

Each token adds a negative number, so the sum prefers short answers. The mean divides by the number of tokens.

</details>

<details>
<summary>Scores of a model at position `t` belong to which token?</summary>

To the token at `t + 1`. The model has read the tokens up to `t` and predicts the next one.

</details>
