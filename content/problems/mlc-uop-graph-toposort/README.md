---
name: mlc-uop-graph-toposort
title: The same work, done once
tags: [compilers, graphs, recursion]
difficulty: Intermediate
---

## Statement

In $(a + b) \cdot (a + b) + (a + b)$ the sum stands three times, but one needs to compute it only once. A compiler turns such a formula into a list of instructions, in which each different piece of work stands once and is used by its number from then on.

An expression is a whole number, the name of a variable, or an operation `(op, left, right)` with `"+"`, `"-"` or `"*"`, as in [the problem on simplifying](mlc-algebraic-simplification). An instruction is one of these tuples:

| | |
| --- | --- |
| `("const", 3)` | the number 3 |
| `("load", "x")` | the value of the variable `x` |
| `("+", 0, 2)` | the results of the instructions 0 and 2, added |

Write two functions.

- `to_program(expr)` returns the list of instructions. The number of an instruction is its place in the list. Both inputs of an operation stand before it, and no instruction stands twice.
- `run(program, values)` carries out the instructions in order, with the dictionary `values` for the variables, and returns the result of the last one.

### Example

Eleven names and operations stand in the formula, and five instructions do the work.

```python
total = ("+", "a", "b")
program = to_program(("+", ("*", total, total), total))
for i, instruction in enumerate(program):
    print(i, instruction)
print(run(program, {"a": 2, "b": 3}))
```

```text output
0 ('load', 'a')
1 ('load', 'b')
2 ('+', 0, 1)
3 ('*', 2, 2)
4 ('+', 3, 2)
30
```

### Rules

- The order is the one in which a person would work: first everything for the left side, then everything for the right side, then the operation itself. What is in the list already is not added again.
- Two pieces of work are the same if they have the same operation and the same inputs in the same order. `a + b` and `b + a` are different here.
- An expression is at most a few hundred operations deep, so a function may call itself.

### Hints

<details>
<summary>Hint 1: a helper that returns a number</summary>

Write a function that makes sure that an expression is in the program, and returns the number of its instruction. For an operation, it calls itself for both sides first. What does it then know about the two sides?

</details>

<details>
<summary>Hint 2: is it there already?</summary>

If both sides are numbers of instructions, the whole instruction is a small tuple. A dictionary from instructions to their numbers tells whether it is known.

</details>

## Theory

### Why comparing is cheap here

Whether two large expressions are the same seems to need a walk through both. Here it does not. If equal pieces have been given equal numbers from the inside to the outside, two operations are the same exactly if they have the same sign and the same two numbers. One look into a dictionary decides it, however large the expressions behind the numbers are. The trick is called *hash consing*, and the numbers *value numbers*.

### Why the order comes for free

An instruction is added only after both of its inputs have a number, and so their numbers are smaller. A list in which everything stands after what it needs is a [topological order](dl-core-topological-sort). Building it in this way, one never has to sort.

## Explanation

`program` and the dictionary hold the same instructions, once by number and once by content. If an instruction is new, it is added to both, and its number is the length of the list before.

The tags `"const"` and `"load"` are needed. Without them, the number 3 and the instruction with the number 3 would look the same, and the program could not tell which one is meant.

Compilers for tensor programs go one step further. They do not build a tree first, but make every new node through such a dictionary, so that two equal nodes never exist at all. A formula in which each line uses the one before twice has more than $2^{50}$ parts after fifty lines when it is written as a tree, and 51 nodes when it is written in this way.

For tensors the gain is not only time. A result that is needed twice has to stay in memory in between. So the best program is not always the shortest one.

## Afterwards

<details>
<summary>How does a compiler find that a large expression occurs twice, without comparing the two as a whole?</summary>

It gives numbers to equal pieces from the inside to the outside. Two operations are the same if they have the same sign and the same numbers as inputs, and a dictionary tells this in one look.

</details>

<details>
<summary>What does a topological order promise?</summary>

Everything stands after what it needs. One can carry it out from the first to the last.

</details>
