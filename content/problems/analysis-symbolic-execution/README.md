---
name: analysis-symbolic-execution
title: The one input in four billion that crashes it (symbolic execution)
tags: [program analysis, symbolic execution, testing]
difficulty: Mastery
---

## Statement

A program takes a number of 32 bits, and for a single one of them it crashes. A million random tests will almost surely miss it. *Symbolic execution* runs the program with the letter $x$ in place of a number. Every variable then holds a formula in $x$. At each branch it follows both ways, and notes for each of them what must be true of $x$. At the end of a way it knows exactly which inputs lead there.

Here, all formulas are of the form $a x + b$ with whole numbers, kept as a pair `(a, b)`. A program is a list of instructions, run from number 0 on:

- `("set", name, expr)`: `expr` is a whole number, a name, `("+", left, right)`, `("-", left, right)` or `("*", number, right)`, where `number` is a whole number.
- `("if", left, right, target)`: if `left < right`, go on with the instruction `target`, and otherwise with the next one. Both sides are expressions.
- `("crash",)`: the program stops with an error.

It ends well when it arrives at `len(program)`. The variable `"x"` holds the input at the start.

Write three functions.

- `value(expr, state)` returns the pair `(a, b)` of an expression. `state` is a dictionary from each name to its pair.
- `inputs_below(left, right, low, high)` gets two pairs, and returns the first and the last whole number $x$ from `low` to `high` for which `left < right`. These $x$ always follow each other without a gap. If there is none, return any two numbers of which the first is larger.
- `paths(program, low, high, steps=1000)` returns all ways through the program for the inputs from `low` to `high`: a sorted list of `(first, last, how)`. The inputs from `first` to `last` take this way, and `how` is `"end"`, `"crash"` or `"unfinished"`.

### Example

```python
program = [
    ("set", "y", ("-", ("*", 5, "x"), 20)),  # 0  y = 5 * x - 20
    ("if", "x", 1000, 5),                    # 1  if x < 1000 go to 5
    ("if", "y", 61720, 5),                   # 2  if y < 61720 go to 5
    ("if", 61720, "y", 5),                   # 3  if 61720 < y go to 5
    ("crash",),                              # 4
]
for way in paths(program, -(2**31), 2**31 - 1):
    print(way)
```

```text output
(-2147483648, 999, 'end')
(1000, 12347, 'end')
(12348, 12348, 'crash')
(12349, 2147483647, 'end')
```

Four ways, and they cover all inputs without a gap. The third one is the test that nobody would have written: $5 \cdot 12348 - 20 = 61720$.

### Rules

- Two inputs take the same way if every condition that they meet has the same answer for both, in the same order. Each way stands in the list once. A way that no input takes does not stand there.
- A way that has run `steps` instructions and stands before another `"set"` or `"if"` is `"unfinished"`. To arrive at a `"crash"` or at the end costs no step.
- Drop a way as soon as no input is left for it. Otherwise 40 branches that ask the same question make $2^{40}$ ways.
- Numbers are whole and as large as needed. Nothing overflows.
- Every name is set before it is read. The program that is passed in is not changed.

### Hints

<details>
<summary>Hint 1: a condition is a border</summary>

$a_1 x + b_1 < a_2 x + b_2$ is the same as $k x < m$ with $k = a_1 - a_2$ and $m = b_2 - b_1$. What does it say about $x$ if $k$ is positive? If it is negative? If it is 0?

</details>

<details>
<summary>Hint 2: division of whole numbers</summary>

For $k > 0$, the largest $x$ with $k x < m$ is the largest one with $k x \le m - 1$. Python's `//` rounds down, also for negative numbers, and that is what you need here. For a negative $k$, turn all signs around first.

</details>

<details>
<summary>Hint 3: the ways as a list of things to do</summary>

A way that is not finished consists of the number of the next instruction, the state, the first and last input, and the number of steps. Keep these in a list. Take one out, do one instruction, and put back one or two. "Not left below right" is a condition of the same kind: $right < left + 1$, since all are whole numbers.

</details>

## Theory

### Each way is an exact statement

A test says something about one input. A way says something about all inputs from `first` to `last`: they run through the same instructions, and the formulas give the value of each variable for each of them. If the list has no `"crash"` and no `"unfinished"`, that is a proof for all inputs, with a handful of runs.

Here it stays this simple because every condition cuts the inputs at one point. What is left of an interval after such a cut is an interval again, so a way needs only two numbers to remember all its conditions.

### Where it ends: loops

Take a loop that counts up to $x$. Each number of rounds is a way of its own, so there are as many ways as inputs. This is called *path explosion*, and it is why there is a limit of steps. With the limit, the crash that was found is real, and "no crash found" holds only as deep as one has looked.

[Intervals for each variable](analysis-intervals) have the opposite character: they put all ways together, come to an end with every loop, and pay with false alarms.

## Explanation

The state of a way is never changed, but copied with one new entry. Two ways that part at a branch begin with the same state, and if one wrote into it, the other would see it.

The two places for mistakes are the border and the signs. For $3x < 10$ the last $x$ is 3, and for $3x < 9$ it is 2, so $m // k$ is wrong in the second case and $(m - 1) // k$ is right in both. With a negative $k$, the inputs lie on the other side of the border.

Tools such as KLEE do this with real programs, with many inputs at once and with memory. The conditions of a way are then no interval, but a formula over bits, and a solver looks for an input that fulfills it. Such solvers are built around the search for [values that make a formula true](verify-dpll). From each way comes one concrete input, so a found crash is always a test that one can run.

Fuzzers go another way: they run the program a million times with inputs that they change at random, and keep those that reach new places. That is far faster for each run, and stuck at a condition such as `y == 61720`. Many tools do both in turn.

## Afterwards

<details>
<summary>What does a program compute with in a symbolic execution, and what is collected at each branch?</summary>

With formulas in the input in place of numbers. Each branch adds a condition on the input, and all conditions of a way together say which inputs take it.

</details>

<details>
<summary>Why can a random test hardly find a crash behind y == 61720, and why can symbolic execution?</summary>

One input of four billion fulfills it. Symbolic execution does not try inputs, it solves the condition for x.

</details>

<details>
<summary>What is path explosion?</summary>

The number of ways doubles with each branch that depends on the input, and a loop makes one way for each number of rounds. So one needs a limit, and beyond it nothing is known.

</details>
