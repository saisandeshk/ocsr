---
name: verify-weakest-precondition
title: From the goal back to the beginning (weakest precondition)
tags: [verification, proofs, logic]
difficulty: Advanced
---

## Statement

A test asks: "I begin like this, where do I end up?" A proof asks the other way around: "I want to end up here, where may I begin?" The answer can be computed, line by line from the last one to the first, by rewriting the goal. Without loops, the formula that comes out is true for exactly those states from which the program reaches the goal. It is called the *weakest precondition*.

Expressions and formulas are nested tuples: a whole number, a name, or `(kind, left, right)` with one of the kinds `"+"`, `"-"`, `"*"`, `"=="`, `"<="`, `"and"`, `"implies"`, and also `("not", formula)`. A program is a list of statements. For a goal $Q$ behind the statement, this has to hold before it:

| statement | before it |
| --- | --- |
| `("set", x, e)` | $Q$ with each $x$ replaced by $e$ |
| `("assert", c)` | $c$ and $Q$ |
| `("if", c, then, other)` | ($c$ implies what `then` needs for $Q$) and (not $c$ implies what `other` needs for $Q$) |
| `("while", c, inv, body)` | the [invariant](verify-loop-invariant) `inv`, which somebody has written there |

A loop gives two more formulas, and these must be true in *every* state:

- `inv` and `c` implies what `body` needs for `inv`,
- `inv` and not `c` implies $Q$.

Write three functions.

- `substitute(expr, x, value)` returns the expression in which each name `x` is replaced by the expression `value`.
- `weakest(program, goal)` returns a pair: what has to hold before the program, and the list of all formulas from its loops, in any order. Without a loop, the list is empty.
- `counterexample(start, program, goal, states)` returns the first of the states in which one of these is false: "`start` implies what has to hold before the program", or a formula from a loop. If there is none, it returns `None`.

`value(expr, state)` computes an expression or a formula, and `show(expr)` makes it readable. Both are given.

### Example

A binary search takes the middle of two places with `mid = (low + high) // 2`. In a language with numbers of 32 bits, the sum must not be too large. What has to hold before the program? And what does a second line change?

```python
fits = ("<=", "s", 2_147_483_647)
program = [("set", "s", ("+", "low", "high")), ("assert", fits)]
before, _ = weakest(program, ("<=", 0, "s"))
print(show(before))

program = [("set", "low", ("+", "low", 1)), *program]
before, _ = weakest(program, ("<=", 0, "s"))
print(show(before))
```

```text output
(((low + high) <= 2147483647) and (0 <= (low + high)))
((((low + 1) + high) <= 2147483647) and (0 <= ((low + 1) + high)))
```

This mistake stood in the binary search of Java's library for nine years. It shows only in arrays with more than a billion entries. The formula names the condition at once.

### Rules

- For assignments and assertions, build the formulas exactly as in the table, with `("and", c, Q)` for an assertion, and do not simplify them. For branches and loops, any formula that says the same will do.
- What stands before a loop is its invariant, unchanged. A loop gives two formulas, and loops in its body or in a branch give their own in addition.
- `counterexample` stops at the first state that it finds. `states` may be a generator.
- In a formula, a name stands for the value of the variable at that place. Names that differ are different variables, such as `x` and `xx`.
- Nothing that is passed in is changed.

### Hints

<details>
<summary>Hint 1: why the assignment is this short</summary>

After `x = x + 1`, `x <= 10` shall hold. What has to be at most 10 before that line, expressed with the old `x`? You have replaced one letter.

</details>

<details>
<summary>Hint 2: the direction</summary>

Go through the statements from the last to the first. In each step, the goal is replaced by what the statement needs for it. At the end, the goal is the answer.

</details>

<details>
<summary>Hint 3: branches and bodies are programs</summary>

Both sides of an `if` and the body of a loop are lists of statements. Which function says what such a list needs for a goal? For the body of a loop, which goal is it? Keep the lists that come back from these calls.

</details>

## Theory

### Why backward and not forward

The rule for the assignment looks the wrong way round. One is tempted to say: if $Q$ holds before `x = e`, then $Q$ with $e$ in place of $x$ holds after it. Try it with `x = 5` and the sentence $x = 3$. It would say that $5 = 3$ holds afterwards.

Backward it is right, and for a plain reason. After the assignment, $x$ has the value that $e$ had before. So $Q$ says about the new $x$ exactly what $Q$ with $e$ in its place says about the old state. Both have the same truth value in every state, so nothing is lost and nothing is demanded without need. This is why the result is the *weakest* condition: every other one from which the goal follows implies it.

### What a loop costs

For a loop there is no such formula in general, since nobody knows the number of rounds. The invariant takes its place. The two additional formulas are its step and its end, and its beginning is what the program in front of the loop has to provide. They have to hold in every state and not only for the ones at the start, because the loop meets states that nobody has listed.

With this, a program with loops has become a list of formulas without any program in it. That the loop ends is not among them and has to be proved on its own.

## Explanation

`weakest` calls itself for each part that is a program, and the goal is handed from the last statement to the first. Only the loop breaks the chain. What comes behind it goes into one of its two formulas, and what comes before it sees only the invariant. So whatever is needed after the loop has to be in the invariant, even if the loop does not touch it.

`counterexample` tries a finite number of states. That finds most mistakes, and is no proof. Verifiers such as Dafny or Frama-C make the same formulas and give them to a solver, which either proves them for all numbers or finds a state in which they fail. Behind it is a search as in [the next problem](verify-dpll), with rules for numbers in addition.

A formula can become large. After `x = x + x`, each `x` in the goal stands there twice, and after thirty such lines there are a billion of them. Verifiers give each new value a name of its own instead.

The method is from Edsger Dijkstra, 1975, and builds on the rules of Tony Hoare from 1969.

## Afterwards

<details>
<summary>What is the weakest precondition of a program for a goal?</summary>

The condition that holds in exactly those states from which the program reaches the goal. Every other sufficient condition implies it.

</details>

<details>
<summary>How does one compute it for x = e?</summary>

Replace each x in the goal by e. After the assignment, x has the value that e had before.

</details>

<details>
<summary>Which formulas does a loop with an invariant give?</summary>

The invariant and the condition imply that the invariant holds after one round. The invariant without the condition implies the goal. And before the loop, the invariant has to hold.

</details>
