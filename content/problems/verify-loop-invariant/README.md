---
name: verify-loop-invariant
title: What stays true in every round? (loop invariants)
tags: [verification, proofs, loops]
difficulty: Intermediate
---

## Statement

A loop may run a million times, and no proof can follow it round by round. The way out is a sentence about the variables that is true before the first round and that no round can make false. It is then true at the end as well, however many rounds there were. Such a sentence is a *loop invariant*.

A state is a dictionary with the values of all variables. The loop `while guard: body` begins in some state for which `start` holds, and afterwards `goal` should hold. An invariant $I$ proves this if it fulfills three demands, for **every** state $s$:

1. `"start"`: if `start(s)`, then $I(s)$.
2. `"step"`: if $I(s)$ and `guard(s)`, then $I(\text{body}(s))$.
3. `"goal"`: if $I(s)$ and not `guard(s)`, then `goal(s)`.

Write `failure(states, start, guard, body, goal, invariant)`, which tries all three on the given states. It returns `None` if none of them is broken. Otherwise it returns a pair: the name of the first demand that is broken by some state, and the first such state.

Then find an invariant yourself. This loop computes $x^n$ for $n \ge 0$ with few multiplications:

```python
r, b, e = 1, x, n
while e > 0:
    if e % 2 == 1:
        r = r * b
    b, e = b * b, e // 2
# now r == x ** n
```

Write `power_invariant(s)`. It gets a state with the keys `"x"`, `"n"`, `"r"`, `"b"` and `"e"`, and returns whether your invariant holds in it. The tests ask `failure` about it.

### Example

The loop `while i < n: i = i + 1; s = s + i` starts with `i = s = 0` and should end with the sum of the numbers up to `n`. Four attempts at an invariant:

```python
numbers = [(n, i, s) for n in range(5) for i in range(6) for s in range(16)]
states = [dict(n=n, i=i, s=s) for n, i, s in numbers]
loop = dict(
    start=lambda t: t["i"] == 0 and t["s"] == 0,
    guard=lambda t: t["i"] < t["n"],
    body=lambda t: {**t, "i": t["i"] + 1, "s": t["s"] + t["i"] + 1},
    goal=lambda t: t["s"] == t["n"] * (t["n"] + 1) // 2,
)
attempts = [
    lambda t: t["i"] <= t["n"],
    lambda t: t["s"] != 2,
    lambda t: t["s"] == t["i"] * (t["i"] + 1) // 2,
    lambda t: t["s"] == t["i"] * (t["i"] + 1) // 2 and t["i"] <= t["n"],
]
for invariant in attempts:
    print(failure(states, **loop, invariant=invariant))
```

```text output
('goal', {'n': 0, 'i': 0, 's': 1})
('step', {'n': 1, 'i': 0, 's': 1})
('goal', {'n': 0, 'i': 1, 's': 1})
None
```

The second one is true in every run, since `s` goes through 0, 1, 3, 6 and so on. It is no invariant all the same: from `i = 0` and `s = 1`, a round makes it false. That this state never occurs is something that the sentence itself would have to say.

### Rules

- The demands are tried in the order 1, 2, 3, each for all states in the order in which they come, before the next one is tried.
- For `"step"`, the pair contains the state before the round.
- `body` returns a new state. It may lie outside `states`, and the invariant is asked about it too.
- `states` may be a generator, which can be gone through only once.
- `power_invariant` is asked about many states that no run reaches, with `r` and `b` below 0 and with a negative `e`. It must not fail with an error there. `n` is never negative.

### Hints

<details>
<summary>Hint 1: three loops, not one</summary>

A state that breaks the third demand may come before one that breaks the first. So one loop over the states for each demand, one after the other.

</details>

<details>
<summary>Hint 2: what does the fast power still have to do?</summary>

Follow the loop for $x = 3$ and $n = 5$, and write down `r`, `b` and `e` at the head of the loop. The result is 243 in the end. Which computation with `r`, `b` and `e` gives 243 in every line?

</details>

<details>
<summary>Hint 3: the end of the loop</summary>

The loop stops when `e > 0` is false. For the goal, `e` has to be exactly 0 then. What does your sentence have to say about `e`?

</details>

## Theory

### It is induction

The first demand is the beginning of an induction, and the second one is its step. Together they say: at the head of the loop, the invariant holds after 0 rounds, after 1, after 2, and so on. When the loop stops, the guard is false, and the invariant still holds. The third demand turns these two facts into the goal.

The step may use only what the invariant says, as the step of an induction may use only the claim for $n$. That is why a true sentence can fail, and why the remedy is often to claim *more*. A stronger sentence is harder to keep, and gives more to work with.

### What the three demands do not say

They say nothing about whether the loop stops. For that, one needs a second idea: a whole number that gets smaller in each round and never falls below 0. In the fast power this is `e`.

## Explanation

The invariant of the fast power is $r \cdot b^e = x^n$: what is done already, times what is still to do, is the result. An even $e$ is halved while $b$ is squared, and $b^e = (b^2)^{e/2}$. For an odd $e$, one factor $b$ goes over to $r$ first. At the start, $r = 1$ and all the work is still to be done. At the end, $e = 0$ and $b^e = 1$, so $r$ is the result.

The part $e \ge 0$ looks superfluous. Without it, the state $r = 2$, $b = 2$, $e = -1$ fulfills the invariant for $x^n = 1$. The guard is false there, and $r$ is not 1.

Trying many small states is no proof, but it finds wrong invariants quickly. Verifiers such as Dafny ask for the invariant in the source text, and then prove the three demands for all states, with a solver for formulas. The proof is their work, and the idea is yours. How the demands become formulas is the subject of [weakest preconditions](verify-weakest-precondition).

## Afterwards

<details>
<summary>Which three things does a loop invariant have to fulfill?</summary>

It holds before the first round. If it holds and the loop goes on, it holds after one more round. If it holds and the loop stops, the goal follows.

</details>

<details>
<summary>A sentence is true in every round of every run, and still it is no invariant in a proof. How can that be?</summary>

The step has to work from every state that the sentence allows, also from those that no run reaches. If it allows too many, one has to claim more.

</details>

<details>
<summary>What is the invariant of the fast power?</summary>

What is done, times what is still to do, is the result: r times b to the power of e is x to the power of n, with e not below 0.

</details>
