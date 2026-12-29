---
name: theory-busy-beaver
title: Will it ever stop? (Turing machines and the busy beaver)
tags: [turing machines, computability]
difficulty: Advanced
---

## Statement

A Turing machine is the smallest thing that can compute whatever a computer can. It has a tape without ends, a head that stands at one cell, and a few states. Can one tell from its table whether it ever stops? For very small machines one can: try all of them, and see how long the slowest one takes that does stop. This record has a name, the *busy beaver*.

The tape is filled with 0. The machine begins in state A. In each step it looks at the symbol under its head, 0 or 1, and its table says three things: what to write there, whether to go one cell to the left or right, and the next state. State H means that it stops.

A table is written as text: `"1RB1LB_1LA1RH"`. The parts between the underscores belong to the states A, B, C and so on. The first three characters of a part are for the symbol 0, the last three for the symbol 1. So here state A does `1RB` when it sees a 0: write 1, go right, continue in B.

Write

- `run(table, limit)`: a pair `(steps, ones)` when the machine stops after at most `limit` steps: how many steps it made, and how many 1s are on the tape then. `None` if it has not stopped by then.
- `stopping_times(states, limit)`: this for all tables with so many states. A list `count` with `limit + 1` entries, where `count[t]` is the number of tables that stop after exactly $t$ steps.

With $n$ states, a table has $2n$ entries, and each is one of $2 \cdot 2 \cdot (n+1)$: a symbol, a direction, and one of the $n$ states or H. That makes $(4(n+1))^{2n}$ tables.

### Example

The best machines with 2, 3 and 4 states. Then all 20,736 machines with 2 states: how many of them stop after 1, 2, 3 steps and so on?

```python
print(run("1RB1LB_1LA1RH", 100))
print(run("1RB1RH_1LB0RC_1LC1LA", 100))
print(run("1RB1LB_1LA0LC_1RH1LD_1RD0RA", 1000))
count = stopping_times(2, 12)
print(count, 12**4 - sum(count))
```

```text output
(6, 4)
(21, 5)
(107, 13)
[0, 6912, 2304, 384, 128, 16, 40, 0, 0, 0, 0, 0, 0] 10952
```

After 6 steps, every machine with 2 states that stops at all has stopped. The other 10,952 run forever.

### Rules

- The step that leads to H counts, and it also writes and moves.
- A machine that stops with its step number `limit` has stopped in time. With `limit` 0 none has.
- `stopping_times` counts every table, also those that differ only in entries that are never used. It is tested with 1 and 2 states.
- The head may go left of where it began, as far as it wants.

### Hints

<details>
<summary>Hint 1: a tape without ends</summary>

At any time, only finitely many cells hold a 1. What if you store only those, for example in a set with their positions?

</details>

<details>
<summary>Hint 2: reading the table</summary>

`table.split("_")` gives the part of each state. The entry for the symbol `s` begins at place `3 * s` of the part. The state of a letter is its place in the alphabet.

</details>

<details>
<summary>Hint 3: all tables</summary>

Make a list of all entries, such as `"0LA"`. `itertools.product(entries, repeat=2 * states)` gives every way to fill the places of a table.

</details>

## Theory

### If one knew the record, one could decide everything

Let $S(n)$ be the largest number of steps that a machine with $n$ states makes before it stops, among all that do stop. This number exists: there are finitely many machines.

Suppose somebody gave you a program that computes $S(n)$. Then you could tell for any machine whether it stops. Compute $S(n)$ for its number of states, and let it run for that many steps. If it has not stopped by then, it never will.

But no program can tell this for all machines. Suppose `stops(p)` could, for every program `p`. Then write a program that calls `stops` on itself, and does the opposite of what it says: if the answer is yes, it runs forever, and if it is no, it stops. Whatever `stops` says about it is wrong. So `stops` does not exist, and neither does a program for $S$.

An upper limit would do as well. If a program could compute some $f$ with $f(n) \ge S(n)$ for all $n$, it would be enough to wait for $f(n)$ steps. So there is no such $f$: whatever a program can compute, $S$ is larger somewhere.

### What is known

| states | $S(n)$ |
| --- | --- |
| 1 | 1 |
| 2 | 6 |
| 3 | 21 |
| 4 | 107 |
| 5 | 47,176,870 |

The last one was proved in 2024, with a proof that a computer has checked. For 6 states, there is a machine that stops after more steps than can be written down with digits. Among the machines with 6 states is also one of which nobody knows whether it stops, and the question looks like a famous open problem on numbers, the Collatz conjecture.

## Explanation

The set holds the positions of the 1s. Then a tape without ends costs only as much memory as there are 1s on it, and "how many ones" is its length. A list would need a rule for what happens at its left end, and with an index of -1 Python would quietly read the other end.

`stopping_times` reports honestly what one can see: how many have stopped by now. That the others never stop is a statement of another kind. It needs a proof. For 2 states, short ones are enough: most of the others run in one direction forever, or come back to the same state and tape. For 5 states, it took decades.

This is the limit of every tool that looks for endless loops in programs. It can be right about many of them. But if it always gives an answer, it is wrong about some, and if it is never wrong, it has to say "I do not know" at times.

## Afterwards

<details>
<summary>Why can no program tell for every program whether it stops?</summary>

Because one could write a program that asks it about itself and then does the opposite. The answer would be wrong for that program.

</details>

<details>
<summary>What could one do if the busy beaver numbers could be computed?</summary>

Decide whether any machine stops: let it run for as many steps as the record for its number of states. If it is still running then, it never stops.

</details>

<details>
<summary>A tool warns of endless loops and always answers yes or no. What do you know about it?</summary>

It is wrong for some programs. A tool that is never wrong has to leave some questions open.

</details>
