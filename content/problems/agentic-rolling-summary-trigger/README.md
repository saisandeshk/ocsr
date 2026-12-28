---
name: agentic-rolling-summary-trigger
title: Summarize now, or wait? (two limits, as in a thermostat)
tags: [agents, memory, cost]
difficulty: Intermediate
---

## Statement

A model reads the whole talk again in every step. What stood in the same place the last time is still in the *cache* of the service, and costs only a tenth. When the talk gets too long, one replaces the oldest messages with a short summary. But the summary stands at the beginning, so nothing behind it is where it was, and once everything costs the full price again.

If one removes only as much as is needed, the talk is too long again one message later. So there are two limits: one begins when there are more than `high` tokens, and goes down to `low`.

Write two functions. `sizes` has the tokens of the messages, the oldest first.

- `fold(sizes, low, summary)` returns how many of the oldest messages have to go, so that a summary of `summary` tokens and the messages that stay have at most `low` tokens together. It is the smallest such number, and 0 if the messages have at most `low` tokens anyway. The last message always stays. If that is not possible, it is a `ValueError`.
- `cost(sizes, high, low, summary)` plays a talk in which these messages come one after another. After each of them, the model reads everything. If there are more than `high` tokens, one folds before that, and the summary becomes the first message. It returns the pair of the whole cost and the number of times that was folded.

A token that was read in the step before, too, costs 0.1, a new one 1. In a step with folding, all tokens cost 1.

### Example

A talk of 200 messages with 100 tokens each. The upper limit stays the same, the lower one falls.

```python
print(fold([300, 100, 100, 100], 450, 200))
print(cost([100, 100, 100], high=250, low=200, summary=50))
for low in (1900, 1500, 1000, 500):
    print(low, cost([100] * 200, high=2000, low=low, summary=100))
```

```text output
2
(360.0, 1)
1900 (201000.0, 90)
1500 (89400.0, 30)
1000 (60730.0, 17)
500 (46680.0, 12)
```

### Rules

- `low` is at most `high`.
- An older summary is a message like any other when it is folded again.
- The call that writes the summary is not counted. The tests allow for rounding.

### Hints

<details>
<summary>Hint 1: one step without folding</summary>

If there were 300 tokens before and a message of 100 comes, the step costs 30 + 100.

</details>

<details>
<summary>Hint 2: the list after folding</summary>

If `k` messages go, the new list is `[summary, *context[k:]]`. The new message is the last one in it.

</details>

## Theory

### The thermostat

A heating that switches on below 20 degrees and off above 20 degrees would click on and off all day. So it switches on at 19 and off at 21. The distance between the two limits decides how often it switches. Engineers call this *hysteresis*.

Here, switching costs the full price for everything that is left. With messages of $m$ tokens, there are about $(\text{high} - \text{low}) / m$ steps between two summaries.

### What the lower limit costs

A lower `low` is cheaper in two ways. One folds less often, and there is less to read afterwards. But everything that is folded survives only as far as the summary has it. The price is what the model no longer knows, and the function does not see that.

## Explanation

In the first line of the example, one message is enough: 200 for the summary and 300 for the rest are too many by 50, so a second one has to go.

The summary has to be written, too. That is a call of its own, and written tokens often cost five times as much as read ones. This is one more reason for folding seldom and thoroughly.

A summary of a summary of a summary is a copy of a copy. Each time, details get lost, and nobody decides which ones. What must not get lost belongs into a file or into the fixed part at the beginning: the task, decisions, names of files, what is still to do.

It is cheaper to [empty old answers of tools](agentic-context-window-trimming) first. That breaks the cache as well, from the first emptied message on, so it is better done for many at once.

## Afterwards

<details>
<summary>Why does summarizing the beginning of a talk make the next step expensive?</summary>

The service keeps what it has read only as long as the text from the beginning on is the same. A new beginning makes everything behind it new.

</details>

<details>
<summary>What are two limits instead of one good for?</summary>

With one, the talk crosses it again and again, and each time costs. With two, there is room after each summary, and many steps pass until the next one.

</details>
