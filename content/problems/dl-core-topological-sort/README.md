---
name: dl-core-topological-sort
title: In which order do gradients flow?
tags: [deep-learning, autograd, graphs]
difficulty: Advanced
---

## Statement

A [`Value`](dl-core-graph-node) hands its gradient on to what it was made from. It must not do that too early. If a value was used in two places, its gradient is complete only when both have sent their share. Handing on half a gradient gives a wrong result, and nobody notices.

So before anything flows, the graph is put in order. Write `build_topo_order(root)`. It returns a list with `root` and everything that it was made from, directly or by detours. Each value is in it once, behind all the values in its `_prev`. `root` therefore is the last one. Read from its end, the list is the order for the gradients: a value comes up only after everything that used it.

### Example

`a` is used twice, in the product and in the sum. In the list it stands once, before both.

```python
a, b = Value(2.0), Value(3.0)
product = a * b
total = product + a
order = build_topo_order(total)
print(len(order), order[-1] is total)
print(order.index(a) < order.index(product) < order.index(total))
```

```text output
4 True
True
```

### Rules

- Every value stands behind all the values in its `_prev`, and none stands there twice.
- It works for a chain of 20,000 values. A loss that is added up in a loop makes one, and a function that calls itself for each value stops at about 1,000 in Python.
- `_prev` is a set and has no order of its own. So there may be several right answers.

### Hints

<details>
<summary>Hint 1: first without the long chain</summary>

Write a function that visits a value: if it was here before, do nothing. Otherwise note that it was, visit everything in `_prev`, and only then append the value. Why is every value behind the ones it was made from?

</details>

<details>
<summary>Hint 2: what Python remembers for you</summary>

When a function calls itself, Python puts aside at which value it was, and how far it had come in the loop over `_prev`. Keep the same two things in a list of your own.

</details>

<details>
<summary>Hint 3: how far it had come</summary>

`iter(value._prev)` remembers how far it has come. Look at the last entry of your list. If its iterator gives a value that is new, put that one on top. If it gives nothing any more, the value is finished.

</details>

## Theory

### Why too early is wrong

Take $y = a \cdot b + a$ with $a = 2$ and $b = 3$. The gradient of $a$ is $b + 1 = 4$, a share of 3 from the product and one of 1 from the sum. If $a$ itself was made from something else, say $a = 2c$, it has to wait for both before it hands on $2 \cdot 4 = 8$. Called after the first share it would hand on 2 or 6, and called after each share it would count the first one twice.

An order in which everything stands behind what it depends on is called topological. Each graph without a circle has one, and a computation has no circle, because a value can be made only from values that exist already.

## Explanation

The solution walks through the graph depth first and appends a value when everything it was made from is in the list. It keeps the path from `root` to the present value in a list of its own, with an iterator for each value on it. That is what the interpreter does for a function that calls itself, without its limit of 1,000 calls. `sys.setrecursionlimit` would only move the limit, and may crash the interpreter instead.

`seen` has to be a set. Looking a value up in a list takes longer the longer it is, and a graph of 20,000 values would need 200 million comparisons.

A value goes into `seen` when it is put on the path, not when it is finished. Otherwise a value that is used twice could be on the path twice.

## Afterwards

<details>
<summary>What would go wrong if a value handed its gradient on as soon as it got the first share?</summary>

It would hand on a gradient that is not complete. What it was made from would get too little, or, if it is called again for the next share, something would be counted twice.

</details>

<details>
<summary>How do you turn a recursive walk into a loop?</summary>

Keep a list of what the calls would remember: the node, and how far the loop over its neighbors has come. The last entry is the present call.

</details>
