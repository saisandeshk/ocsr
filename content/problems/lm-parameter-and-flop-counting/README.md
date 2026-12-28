---
name: lm-parameter-and-flop-counting
title: How many days will it take?
tags: [scaling-laws, counting, cost]
difficulty: Intermediate
---

## Statement

Before a large training begins, somebody has to say what it will cost. The answer comes from a few numbers: how many weights, how many tokens, how fast the cards are. It is a calculation for the back of an envelope, and it is right up to a few percent.

Training on one token costs two things. Every weight takes part in a multiplication and an addition on the way forward, and in twice as much on the way back: 6 operations. And in every layer, the token is compared with all $T$ places of its text, which costs $12\, d\, T$ operations, forward and back, for vectors of length $d$. So for a model with $N$ weights and $L$ layers:

$$\text{operations for a token} = 6N + 12\, L\, d\, T$$

- `training_operations(weights, layers, width, context, tokens)` returns the operations for the whole training, a `float`.
- `days(operations, cards, peak, share)` returns how many days it takes. Each card can do `peak` operations per second, and reaches the given share of that in practice.
- `attention_share(weights, layers, width, context)` returns which part of the operations goes into comparing tokens, between 0 and 1.

### Example

GPT-3 had 175 billion weights and read 300 billion tokens. The published number is $3.14 \cdot 10^{23}$ operations. On 1,000 cards of the kind that was usual later, at 312 trillion operations per second and 40 % of that in practice, it would take a month.

```python
gpt3 = dict(weights=175e9, layers=96, width=12288, context=2048)
total = training_operations(**gpt3, tokens=300e9)
print(f"{total:.2e} operations")
print(f"{days(total, cards=1000, peak=312e12, share=0.4):.0f} days")
for context in (2048, 32_768, 131_072):
    print(f"{context:7}: {attention_share(**gpt3 | {'context': context}):.0%}")
```

```text output
3.24e+23 operations
30 days
   2048: 3%
  32768: 31%
 131072: 64%
```

### Rules

- All results are floats, exact up to rounding.
- A day has 86,400 seconds.

### Hints

<details>
<summary>Hint 1: from operations to days</summary>

First ask how many operations all cards together do in one second, in practice.

</details>

<details>
<summary>Hint 2: a share of a sum</summary>

The number of tokens does not matter for the share. Both parts are multiplied by it.

</details>

## Theory

### Where the six comes from

A matrix with $N$ weights multiplied with a vector takes $N$ multiplications and $N$ additions, so $2N$. The way back computes two such products: one for the gradient of the weights, one for the gradient of the input, which goes on to the layer before. Together $2N + 4N = 6N$.

The table of word vectors is included in $N$ although it is only looked up. If the output layer is tied to it, its weights do work there after all.

### When texts get long

The second part grows with the length of the text, and the first does not. In GPT-3, with texts of 2,048 tokens, comparing costs only a few percent. With 131,072 tokens, it is most of the work. That is why much of the research on long texts deals with [attention](txf-modern-sliding-window-attention) that does not look at everything.

## Explanation

The share of the peak is the honest part of the estimate. A card waits for its memory and for the other cards, and 40 % is a good value for a large training. In a first attempt with a new program, 10 % is not unusual. So the number of days depends more on this share than on anything else.

It is also what makes the calculation useful the other way around: measure the tokens per second, multiply by the operations for a token, and divide by the peak. The result says how much there is still to gain.

In reality, some percent are added: cards fail, the training is started again from a [saved state](txf-llmeng-resume-from-checkpoint), and a part of the time goes into measuring how good the model is.

## Afterwards

<details>
<summary>How many operations does it take to train a model with N weights on one token?</summary>

About 6N: two for each weight on the way forward, four on the way back. Comparing the token with the others in a long text comes on top.

</details>

<details>
<summary>Which number in an estimate of the training time is the least certain?</summary>

The share of the peak speed that the cards really reach. It lies between 10 % and 60 %, depending on the program.

</details>
