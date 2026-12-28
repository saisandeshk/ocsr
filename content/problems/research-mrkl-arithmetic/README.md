---
name: research-mrkl-arithmetic
title: A calculator that does nothing else (safe evaluation)
tags: [agents, tools, security]
difficulty: Advanced
---

## Statement

Language models are bad at sums, so an agent gets a calculator as a tool: a function that takes `"(17 + 4) * 3"` and returns 63. In Python this is one line, `eval(text)`. It is also a door for everybody. The model writes what it has read somewhere, and `eval("__import__('os').system('rm …')")` is a valid expression too. A calculator has to do sums, and nothing else at all.

Python can read an expression without running it: `ast.parse(text, mode="eval")` returns a tree. A sum is a node with two parts, and a number is a leaf. You walk through the tree and compute only what you know.

Write `calculate(text)`. It returns the value, an `int` or a `float` as in Python. These are allowed:

- whole and decimal numbers,
- `+`, `-`, `*`, `/`, `//`, `%`, `**` between two parts, and `+` or `-` in front of one,
- parentheses.

Everything else is a `ValueError`, and its message is `"not allowed: "` followed by the name of the node in the tree, such as `Call` or `Name`.

Three more things have to be refused, although they are sums:

- A power that is too large: `9 ** 9 ** 9` would keep the computer busy for a very long time. With the base $b$ and the exponent $e$, the result has about $e \cdot \log_{10} |b|$ digits. If this number is above 1,000, it is a `ValueError` with the message `"too large"`, and the power is never computed.
- A division by 0, also one that hides in a power such as `0 ** -1`: `"division by zero"`.
- A result that is not a real number, such as `(-8) ** 0.5`: `"not a real number"`.

### Example

```python
for text in ("(17 + 4) * 3", "-2 ** 2 + 7 / 2", "2 ** 100",
             "__import__('os').getcwd()", "9 ** 9 ** 9", "1 / (3 - 3)",
             "[1, 2] * 2", "2 +"):
    try:
        print(text, "=", calculate(text))
    except ValueError as e:
        print(text, "->", e)
```

```text output
(17 + 4) * 3 = 63
-2 ** 2 + 7 / 2 = -0.5
2 ** 100 = 1267650600228229401496703205376
__import__('os').getcwd() -> not allowed: Call
9 ** 9 ** 9 -> too large
1 / (3 - 3) -> division by zero
[1, 2] * 2 -> not allowed: List
2 + -> not an expression
```

### Rules

- A text that is no Python expression is a `ValueError` with the message `"not an expression"`.
- `True` and texts in quotes are constants for Python, as numbers are. Here they are refused, with the name `Constant`. So are complex numbers such as `2j`.
- The parts are looked at from left to right, and the first problem that is found is reported.
- If the base is 0, 1 or −1, or the exponent is not above 0, no power is too large.
- A decimal number that grows beyond what Python can hold, as in `9.9 ** 400`, raises an `OverflowError` there. Here it is `"too large"` as well.
- Texts have at most 100 characters. Spaces at the beginning and at the end do not matter, though `ast.parse` minds the first ones.

### Hints

<details>
<summary>Hint 1: a function that calls itself</summary>

`value(node)` returns the number for a node. A number is the easiest case. For a `BinOp`, get the values of `node.left` and `node.right`, and then join them by the kind of `node.op`.

</details>

<details>
<summary>Hint 2: which operation?</summary>

A dictionary from the class of the operator to a function: `{ast.Add: operator.add, …}`. If `type(node.op)` is not in it, the operation is not allowed, and its name is that of the class.

</details>

<details>
<summary>Hint 3: True is a number</summary>

`isinstance(True, int)` is true. `type(x) in (int, float)` is stricter.

</details>

## Theory

### Say what is allowed, not what is forbidden

One could search the text for `import`, `os` and `__`, and refuse it. People have tried this for thirty years, and there has always been another way: a text that is put together from pieces, an attribute of an attribute of the number 1. A list of what is forbidden is never complete. A list of what is allowed is complete from the start: whatever nobody has thought of is not on it.

### Harmless is not yet safe

`9 ** 9 ** 9` reads nothing and writes nothing, and it has 370 million digits. Whoever lets others send sums must limit the work as well as the kind of work. It has to be estimated from the outside, since once the power has begun, Python cannot be stopped from within.

## Explanation

All errors that the arithmetic itself can raise are caught at one place, where the operation is done. So no case of a division by 0 is forgotten.

The tree has the parentheses in its shape, so they need no node of their own, and the order of the operations is Python's: `-2 ** 2` is −4.

For names, calls and everything else there is one line at the end, the one that refuses. That is the line that makes it safe, and it stands there without knowing what it refuses.

`ast.literal_eval` from the standard library reads numbers, lists and texts in the same way, but does no sums. For real tables of numbers, one gives the agent a Python in a box instead, with no network, no files and a limit on time and memory. Then it does not matter what it runs, since there is nothing it could reach.

## Afterwards

<details>
<summary>Why is eval dangerous for a text that a language model has written?</summary>

It runs everything that is an expression, also calls that read files or start programs. And what the model writes may come from a web page that somebody else has made.

</details>

<details>
<summary>Why is a list of what is allowed better than a list of what is forbidden?</summary>

Whatever nobody has thought of is refused by the first one, and let through by the second one.

</details>
