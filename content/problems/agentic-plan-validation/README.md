---
name: agentic-plan-validation
title: Check the whole plan before the first step (plan validation)
tags: [agents, planning]
difficulty: Advanced
---

## Statement

A model has made a plan: find the customer, look up the order, send the money back. The third step uses a tool that does not exist. Whoever runs the plan step by step finds that out after two of them are done, and with other plans one of these would have been a payment. So one reads the plan to its end before anything happens, and tells the model everything that is wrong with it at once.

A plan is a list of steps. A step is a dictionary with `"id"`, `"tool"` and `"args"`, a dictionary of arguments. An argument that is a text `"$x"` stands for the result of the step with the id `x`. `tools` says for each tool which arguments it takes and which it must have: `tools[name] = (required, optional)`, two sets of names.

Write two functions.

`problems(plan, tools)` returns a list of texts, one for each thing that is wrong. Go through the steps in their order, and for each of them ask in this order:

1. Was the id used by an earlier step? `"b: the id is used twice"`
2. Is the tool unknown? `"b: there is no tool refund"`. Then skip 3 and 4.
3. For each required argument that is missing, sorted by name: `"b: amount is missing"`
4. For each argument that the tool does not know, sorted by name: `"b: lookup takes no colour"`
5. For each argument, in the order of the dictionary, that refers to a step that does not come before this one: `"b: $c is not known yet"`

`execute(plan, tools, run)` returns a dictionary from id to result. If `problems` finds anything, it raises a `ValueError` with the problems, one on each line, and nothing is run. Otherwise it calls `run(tool, args)` for each step, with the results of earlier steps in place of the references.

### Example

```python
tools = {"find": ({"name"}, set()), "orders": ({"customer"}, {"since"}),
         "refund": ({"order", "amount"}, set())}
bad = [{"id": "a", "tool": "orders", "args": {"customer": "$b", "until": 3}},
       {"id": "b", "tool": "search", "args": {"name": "Ana"}},
       {"id": "c", "tool": "refund", "args": {"order": "$a"}}]
print(*problems(bad, tools), sep="\n")

good = [{"id": "a", "tool": "find", "args": {"name": "Ana"}},
        {"id": "b", "tool": "orders", "args": {"customer": "$a"}}]
run = lambda tool, args: f"{tool}: " + ", ".join(args.values())
print(execute(good, tools, run))
```

```text output
a: orders takes no until
a: $b is not known yet
b: there is no tool search
c: amount is missing
{'a': 'find: Ana', 'b': 'orders: find: Ana'}
```

### Rules

- Only a text that begins with `$` is a reference, and all that follows is the id. References do not stand inside of longer texts or lists.
- A step that refers to itself refers to something that does not come before it.
- If an id is used twice, both steps are looked at like all others.
- Neither the plan nor its arguments are changed.

### Hints

<details>
<summary>Hint 1: one pass is enough</summary>

Keep a set of the ids that have come so far. It answers the first question as well as the last one. When does the id of a step go into the set?

</details>

<details>
<summary>Hint 2: sets do the counting</summary>

`required - set(args)` are the arguments that are missing. What are the ones that the tool does not know?

</details>

## Theory

### All at once, or one by one?

A check that stops at the first mistake makes the model mend one thing, ask again, find the next one, and so on. Each round costs a call and time. With the whole list, one round is mostly enough. Compilers learned this long ago.

### What can be known beforehand

That a tool exists, that the arguments have the right names, and that each result is there before it is used: all of that stands in the plan and needs no run. What cannot be known is whether the customer will be found, or whether the order was ever paid. For these cases, the plan needs a second look after each step ([what if a step fails?](agentic-replan-after-failure)).

## Explanation

The id goes into the set *after* the arguments were looked at. That is why a step cannot use its own result.

Because the plan is checked as a whole, `execute` need not worry about anything: every reference has a value when it is needed. The check and the run are separate, so one can also show the plan to a person in between, and let them agree before money moves.

HuggingGPT, one of the first systems of this kind, let a model write such plans for other models: find the objects in the picture, then describe them, then read the description aloud. Its references were called `<resource-0>`. The most frequent mistake was a plan that used a result before it was there.

## Afterwards

<details>
<summary>Why check a whole plan before running its first step?</summary>

Mistakes that are written in the plan can be found without doing anything. Found in the middle, some steps are done already and cannot be taken back.

</details>

<details>
<summary>Why report all mistakes of a plan, and not only the first?</summary>

Each round with the model costs time and money. With the whole list, it can mend everything in one of them.

</details>
