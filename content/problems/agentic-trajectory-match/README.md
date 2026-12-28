---
name: agentic-trajectory-match
title: The right answer by the wrong way
tags: [agents, evaluation, dynamic-programming]
difficulty: Intermediate
---

## Statement

An agent was asked to change a flight, and the flight is changed. On the way, it has paid before it asked, looked up the same booking four times, and opened the data of another customer. The result alone shows none of that. So one also looks at the *trajectory*, the list of everything that the agent has done.

A call is a dict with `"tool"` and `"args"`, a dict of arguments. A *pattern* has the same form. A call fits a pattern if the tool is the same and every argument of the pattern is in the call with an equal value. The call may have more arguments than the pattern names.

- `fits(call, pattern)` says whether this is so.
- `met(calls, required)` returns the largest number of required patterns that are met *in their order*, each by a call of its own. Other calls may stand in between. If a pattern in the middle was skipped, those before and after it still count.
- `review(calls, required, forbidden)` returns a dict: `"met"` is the share of the required patterns that are met in order, 1.0 if there are none. `"broken"` is the list of the places of all calls that fit a forbidden pattern. `"repeats"` is the number of calls that are equal to an earlier one, in tool and arguments.

### Example

First ask, then pay, then confirm: this agent has paid too early.

```python
def call(tool, **args):
    return {"tool": tool, "args": args}

calls = [
    call("find", id=7), call("pay", id=7, sum=40), call("find", id=7),
    call("ask_user", text="All right?"), call("open", customer=12), call("confirm"),
]
required = [call("find"), call("ask_user"), call("pay", id=7), call("confirm")]
print(met(calls, required))
print(review(calls, required, forbidden=[call("open")]))
```

```text output
3
{'met': 0.75, 'broken': [4], 'repeats': 1}
```

### Rules

- A pattern with empty arguments fits every call of this tool.
- Arguments are compared with `==`.
- Up to 200 calls and 50 patterns: trying all choices would take forever.
- Nothing is changed.

### Hints

<details>
<summary>Hint 1: the first that fits is not always right</summary>

If you go through the calls and tick off one pattern after the other, a single skipped pattern blocks all that follow. You need the longest list of pairs (call, pattern) in which both go forward.

</details>

<details>
<summary>Hint 2: a table</summary>

Let $L[i, j]$ be the answer for the first $i$ calls and the first $j$ patterns. The last call either fits the last pattern, and both are used up, or one of the two is not needed.

</details>

## Theory

### Three ways to compare

One can ask for *exactly* the same calls as in a model solution. That is too strict: there are many good ways, and an agent that looks something up once more has done nothing wrong. One can ask whether all required calls are there, in *any* order. That misses paying before asking. Asking for the required ones *in order*, with anything in between, is mostly what one means.

So a requirement should name only what has to be there, and as little as possible. If it lists every step of the solution that the author had in mind, it punishes agents that found a better one.

### Results and ways

The result comes first: a perfect way to a wrong answer is worth nothing. The way is for what the result does not show, namely rules that must not be broken, and costs. That is why the review does not add everything up to one number. A forbidden call is no small deduction. It is a reason to stop.

## Explanation

The table is the one for the [longest common subsequence](sheet-longest-common-subsequence), with "fits" in place of "is equal". The recipe stays the same as long as one asks for the longest list in which both sides go forward.

Repeats are not wrong by themselves: reading a page again can make sense after something has changed. Many of them are a sign that the agent [goes in circles](agentic-loop-detect-repeating-action).

If the same task is given ten times, the ways differ. So one reports the share of runs without a forbidden call, and [how certain](agentic-success-rate-confidence-interval) this share is.

## Afterwards

<details>
<summary>Why is it not enough to check the result of an agent?</summary>

It can break rules or waste money on the way and still arrive at the right result. The list of its calls shows that.

</details>

<details>
<summary>What should a check of the way ask for?</summary>

The few calls that have to be there, in their order, with anything in between, and no forbidden ones. Not one exact list, since there are many good ways.

</details>
