---
name: agentic-tool-call-accuracy
title: "Did the agent call the right tools?"
tags: [agents, evaluation, tools]
difficulty: Intermediate
---

## Statement

A test task for an agent often comes with the tool calls that it should make. A call is a pair `(name, arguments)`, where the arguments are a dict that came as JSON. You compare the calls that were made with the expected ones, and count in two directions:

$$\text{precision} = \frac{\text{matches}}{\text{calls made}} \qquad \text{recall} = \frac{\text{matches}}{\text{calls expected}} \qquad F_1 = \frac{2 \cdot \text{precision} \cdot \text{recall}}{\text{precision} + \text{recall}}$$

Useless calls lower the precision, and missing ones the recall. Each expected call can be matched once: an agent that sends the same mail twice has made one call too many.

Write `tool_call_metrics(predicted, expected)`. Both arguments are lists of calls. It returns a dict with four numbers:

- `"precision"`, `"recall"` and `"f1"` for calls that agree in name and arguments,
- `"name_f1"`, the same $F_1$ for the names alone.

A high `name_f1` with a low `f1` tells you that the agent knows what to do and gets the details wrong.

### Example

The mail was sent twice, and the search had a wrong year. Of three calls, one matches. By name, two do.

```python
expected = [("search", {"q": "report", "year": 2025}),
            ("mail", {"to": "ana", "text": "done"})]
made = [("search", {"year": 2024, "q": "report"}),
        ("mail", {"text": "done", "to": "ana"}),
        ("mail", {"text": "done", "to": "ana"})]
for name, value in tool_call_metrics(made, expected).items():
    print(name, round(value, 3))
```

```text output
precision 0.333
recall 0.5
f1 0.4
name_f1 0.8
```

### Rules

- The order of the calls does not matter, and neither does the order of the keys in the arguments, at any depth. The order in a list does.
- If no calls were expected and none were made, all four numbers are 1. If only one of the two lists is empty, they are 0.
- What is passed in stays as it was.

### Hints

<details>
<summary>Hint 1: a dict cannot be counted</summary>

To count calls, you need something that can be a key of a dict, and arguments are dicts themselves. Into what could you turn them, so that equal arguments always look the same?

</details>

<details>
<summary>Hint 2: how many of each</summary>

If a call was made 3 times and is expected 2 times, how many matches is that? And the other way round? `collections.Counter` has an operator for it.

</details>

<details>
<summary>Hint 3: the same work twice</summary>

`f1` and `name_f1` differ only in what is compared. Write the counting once, for two lists of keys.

</details>

## Explanation

`json.dumps(arguments, sort_keys=True)` writes equal arguments as equal texts, with nested dicts included. A `frozenset` of the items would do for flat arguments, but it fails as soon as a value is a list or a dict.

The overlap of two counters, `Counter(a) & Counter(b)`, keeps the smaller number for each key. That is the matching in which every call is used once. With sets, the second mail would disappear, and with `sum(call in expected for call in predicted)` it would be counted as right.

The rule for two empty lists matters more than it seems. Good test sets have tasks in which the right thing is to call nothing, and an agent that holds still has solved them.

Comparing arguments exactly is strict. A date can be written in two ways, and a search text in hundreds. Benchmarks such as the Berkeley Function Calling Leaderboard therefore allow a list of values for each argument, or they run the calls and compare what has changed in the world.

## Afterwards

<details>
<summary>What lowers the precision of tool calls, and what the recall?</summary>

Calls that nobody expected lower the precision. Expected calls that are missing lower the recall.

</details>

<details>
<summary>How do you compare calls whose arguments are nested dicts?</summary>

Write the arguments as JSON with sorted keys. Equal arguments become equal texts, which can be counted.

</details>

<details>
<summary>Why are the matches counted with counters and not with sets?</summary>

The same call can be made twice, and that can be a mistake. A set forgets how often.

</details>
