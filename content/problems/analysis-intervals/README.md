---
name: analysis-intervals
title: Every possible value of a variable, as two numbers (abstract interpretation)
tags: [program analysis, abstract interpretation]
difficulty: Advanced
---

## Statement

Can `a[i]` ever reach past the end of the array? To run the program with all inputs is out of the question. *Abstract interpretation* runs it once with all inputs at the same time: each variable holds an interval, and the interval contains every value that the variable can have there.

A **state** is a dictionary from each variable to a pair `(low, high)`, both ends included. The variables are whole numbers. An end can be `-inf` or `inf`. `None` is the state of a place that no run reaches.

A **program** is a list of statements:

- `("set", x, expr)`, where `expr` is a whole number, a name, `("+", left, right)` or `("-", left, right)`,
- `("if", x, limit, then, other)`: the program `then` if `x < limit`, and otherwise the program `other`,
- `("while", x, limit, body)`: the program `body`, again and again, as long as `x < limit`.

Write three functions.

- `value(expr, state)` returns the interval of an expression. For a sum or a difference, it is the smallest one that contains all results, if the two sides can have any values of their intervals, independent of each other. So `x - x` is $[-2, 2]$ for an $x$ in $[1, 3]$.
- `split(state, x, limit)` returns two states: what is left of the state where `x < limit` holds, and what is left where it does not hold. A side that no value of `x` fulfills is `None`.
- `run(program, state)` returns the state after the program.

After an `if`, both branches are put together with `join(a, b)`, which is given. For a loop, look for a state $H$ that holds at its head, each time the condition is asked:

1. Begin with $H = E$, the state in front of the loop.
2. Compute $N$, the join of $E$ with what the body makes of the part of $H$ in which `x < limit`.
3. If each interval of $N$ lies inside the one of $H$, go to 4. If not, move each end of $H$ that $N$ crosses to `-inf` or `inf`, leave the other ends as they are, and go back to 2.
4. The state after the loop is the part of $N$ in which `x < limit` does not hold.

### Example

```python
program = [
    ("while", "i", 1_000_000_000, [
        ("set", "last", "i"),
        ("set", "down", ("-", "down", 1)),
        ("set", "i", ("+", "i", 1)),
    ]),
]
state = {"i": (0, 0), "last": (0, 0), "down": (5, 5)}
for name, interval in run(program, state).items():
    print(name, interval)
```

```text output
i (1000000000, 1000000000)
last (0, 999999999)
down (-inf, 5)
```

The loop has a billion rounds, and the analysis goes through its body three times. It finds that `i` is exactly a billion afterwards, and that an array read at `last` needs a billion places and no more. For `down` it finds an upper end only: nothing in the program says where it stops.

### Rules

- Every name that a program uses is in the state at the start.
- `run(program, None)` is `None`, and so is the state after a loop that never ends.
- Loops and branches can stand inside each other.
- Two states are the same if all their intervals are. Whether an end is an `int` or a `float` does not matter.
- The state and the program that are passed in are not changed.

### Hints

<details>
<summary>Hint 1: the difference of two intervals</summary>

$x$ lies in $[a, b]$ and $y$ in $[c, d]$. For which $y$ is $x - y$ as small as possible?

</details>

<details>
<summary>Hint 2: what is left of an interval</summary>

For whole numbers, `x < limit` means that `x` is at most `limit - 1`. So one end gets a new bound, if it was farther out. When is nothing left?

</details>

<details>
<summary>Hint 3: a loop as a function of its own</summary>

Write a helper that gets the state in front of the loop. It keeps `head`, and in each round it computes the new state from the entry and from `run(body, ...)`. Compare each end of `head` with the new one, and stop if nothing had to move.

</details>

## Theory

### Why the ends jump to infinity

Without step 3, the head of the loop would be $[0, 0]$, then $[0, 1]$, then $[0, 2]$, and a billion rounds later it would be right. The jump is called *widening*. Each end can jump only once, so with $v$ variables, step 2 runs at most $2v + 1$ times, whatever the limit is.

The jump gives away too much: $H$ says $[0, \infty]$ for `i`. But the last computation of step 2 repairs it. From $[0, \infty]$, the condition leaves $[0, 999999999]$, the body makes $[1, 1000000000]$ of it, and joined with the start this is $[0, 1000000000]$. That is why step 4 uses $N$ and not $H$.

### Why the answer can be trusted

At the end, $N$ lies inside $H$. Now follow any real run. When it arrives at the loop, its values lie in $E$, and so in $H$. If they lie in $H$ at the head and one more round is run, they lie in $N$ afterwards, and so in $H$ again. By induction they never leave it.

It did not matter how $H$ was found. Any guess that passes the check of step 3 is right. That is why widening may be as coarse as it likes.

## Explanation

For the difference, the ends are crossed: the smallest value of $x - y$ is the smallest $x$ minus the largest $y$. Whoever subtracts end from end gets $[0, 0]$ for `x - x`. That happens to be right, but `x - y` gets the same answer if `y` has the same interval as `x`, and there it is wrong.

So `x - x` becomes $[-2, 2]$ for an $x$ in $[1, 3]$. The intervals do not know that both sides are the same variable. This is the main weakness of the method: it knows each variable alone and nothing about how two of them hang together. After the loop of the example, `down` is always `5 - i`, and the analysis cannot say so. Finer ones keep bounds for $x - y$ or for any linear combination, and cost much more.

An answer with intervals has two readings. "`i` is below 100" is a proof, for all inputs. "`i` could be 100" is a suspicion, and may be false. The analyzer Astrée works with this idea and many finer kinds of state. It was used to show that the flight control software of Airbus planes contains no division by zero, no overflow and no access outside an array.

## Afterwards

<details>
<summary>What does an interval analysis replace the values of a program by, and what does it lose?</summary>

It keeps the smallest and the largest value for each variable, for all inputs at once. It loses which values lie between them, and how two variables hang together.

</details>

<details>
<summary>What is widening for?</summary>

An end that moves in a loop goes to infinity at once. The analysis then ends after a few rounds, even if the program has a billion of them.

</details>

<details>
<summary>How do you check that a state holds at the head of a loop in every round?</summary>

It contains the state in front of the loop, and one round of the body leads from it back into it. That is induction. How the state was found does not matter.

</details>
