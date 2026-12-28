---
name: research-toolformer-keep-call
title: "Toolformer: keep a call only if it helps"
tags: [research, agents, tools]
difficulty: Intermediate
---

## Statement

How does a model learn when to use a calculator? One could have people mark the places in thousands of texts. The authors of *Toolformer* (Schick and others, 2023) let the model do it by itself. It tries out calls at many places of a text. A call stays in the text if the model can then predict better how the text goes on. The texts with the calls that are left are what it learns from.

For each call there are three lists with the probabilities that the model gives to the tokens that really come next: without any call, with the call but without its answer, and with both. From such a list one calculates a loss in which near tokens count more than far ones:

$$L(p) = -\frac{5 \ln p_0 + 4 \ln p_1 + 3 \ln p_2 + 2 \ln p_3 + 1 \ln p_4}{15}$$

Tokens after the fifth do not count. If there are fewer than five, the sum has fewer terms, and it is still divided by 15.

Write two functions:

- `gain(without, unanswered, answered)` returns how much the answer of the tool lowers the loss: the smaller one of the first two losses minus the third.
- `annotate(text, calls, least)` returns the text with the calls that are kept. A call is a dictionary with `"at"`, the position in the text, `"call"`, `"answer"`, and the three lists `"without"`, `"unanswered"` and `"answered"`. It is kept if its gain is at least `least`. If several calls at the same position would be kept, only the one with the largest gain is. In the text it looks like this: `[Calculator(20 * 64) -> 1280] `, with a space at the end.

### Example

```python
text = "20 parts of 64 m, so 1280 m in all. Opened in May."
calls = [
    {"at": text.index("1280"), "call": "Calculator(20 * 64)", "answer": "1280",
     "without": [0.01, 0.4, 0.9], "unanswered": [0.05, 0.4, 0.9],
     "answered": [0.95, 0.9, 0.9]},
    {"at": text.index("May"), "call": "Calendar()", "answer": "Today is Monday",
     "without": [0.1, 0.9], "unanswered": [0.1, 0.9], "answered": [0.08, 0.9]},
]
for c in calls:
    print(f"{gain(c['without'], c['unanswered'], c['answered']):+.3f}", c["call"])
print(annotate(text, calls, least=0.5))
```

```text output
+1.198 Calculator(20 * 64)
-0.074 Calendar()
20 parts of 64 m, so [Calculator(20 * 64) -> 1280] 1280 m in all. Opened in May.
```

### Rules

- The positions belong to the text as it was passed in. The calls can come in any order.
- Of two calls with the same position and the same gain, the first one stays.
- All probabilities are above 0. The tests allow for rounding in the gain.

### Hints

<details>
<summary>Hint 1: the loss</summary>

`zip([5, 4, 3, 2, 1], p)` stops at the shorter one of the two.

</details>

<details>
<summary>Hint 2: positions that move</summary>

Whatever is put into the text moves everything behind it. If you begin with the last position, the others stay right.

</details>

## Theory

### Why two losses to compare with?

A call by itself can already give something away. After `Calculator(20 * 64)` the model expects a large round number, also without the answer. If the call without its answer helps as much as with it, then the tool was not what helped. So the answer has to be better than both: than no call, and than a call that nobody has answered.

### Why near tokens count more

The answer of a tool should help at this place and not three sentences later. A position at which the number comes right after the call wins against one that lies far before it. In this way, the model also learns *where* a call belongs.

## Explanation

Nobody tells the model what is right. It judges with its own probabilities, and the text itself is the solution, since it is known how it goes on. This is called *self-supervised*, and it is the same idea as in training a language model.

The threshold decides how many examples remain. With a low one, there are many calls that hardly help, and the model later uses tools for nothing. With a high one, there are few examples. The authors took values between 0.5 and 1.

Today's models learn to use tools in other ways: from examples that were written for it, and with [rewards for solved tasks](rl-alignment-grpo-group-relative-advantage). The question of the paper has stayed, though. An agent that calls a tool at every step is slow and expensive. What one wants to know of each call is whether the answer was better with it than without it.

## Afterwards

<details>
<summary>How did Toolformer find out, without any person, whether a call to a tool is useful?</summary>

It compared how well the model predicts the rest of the text with the answer of the tool and without it. If the loss falls by enough, the call is kept as an example.

</details>

<details>
<summary>Why is the loss with an answer also compared with that of a call without an answer?</summary>

The call itself can give a hint. Only what goes beyond that comes from the tool.

</details>
